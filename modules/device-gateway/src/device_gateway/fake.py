"""`FakeCaptureDevice` — fake scriptable de `CaptureDevice`, en horloge
STRICTEMENT logique.

Aucun temps réel : pas de ``time``, pas de ``sleep``, pas de thread.
Le temps n'avance que par ``advance_to(t_ms)``. Le fake rejoue un
DOSSIER d'images depuis disque (contrat `capture-device.md`) : les
fichiers, triés par nom, sont consommés un par un à chaque `shoot`.

Injections (contrat : « le fake DOIT pouvoir injecter ») :
- ``injecter_latence(ms)``          : latence simulée du déclenchement
  (> 500 ms → ``alerte_latence`` sur l'ack, EXG-DEV-024) ;
- ``injecter_ois(actif)``           : OIS actif → `arm` refuse (EXG-DEV-002) ;
- ``injecter_surchauffe(temp_c)``   : température > seuil → retrait du
  cycle (désarmement immédiat + `arm` refusé, EXG-DEV-044) ;
  ``retablir_temperature(temp_c)``  : réintégration possible ;
- ``injecter_interruption_pull(id, apres_octets)`` : échec de `pull` à
  l'offset absolu EXACT ``apres_octets`` (EXG-DEV-054) ;
- ``injecter_corruption(id)``       : sha256 annoncé divergent des
  octets livrés (EXG-INF-017) ;
- ``injecter_terminal_muet()``      : `arm` → ``DeviceUnavailable``
  (EXG-INF-015).

Suppression côté terminal UNIQUEMENT via ``confirme_integrite(id)``,
appelée par le serveur après revérification du sha (EXG-INF-018) ;
avant cela, `pull` est rejouable à volonté.

Le journal (``journal``) enregistre tout ; deux rejeux identiques
produisent deux journaux strictement égaux (oracle §3).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from .erreurs import (
    ArmRefused,
    CaptureRefused,
    DeviceUnavailable,
    ImageInconnue,
    ImageSupprimee,
    IntegriteNonEtablie,
)
from .flux import FluxImage
from .journal import CategorieJournal, EntreeJournal
from .ordres import CaptureOrder, Ready, ShootAck, Telemetrie, horodatage_utc

# Seuil de latence d'alerte ordre → déclenchement (EXG-DEV-024).
SEUIL_ALERTE_LATENCE_MS = 500.0
# Seuil de surchauffe : température de surface ≤ 45 °C (EXG-DEV-039/044).
SEUIL_SURCHAUFFE_C = 45.0


@dataclass
class _ImageStockee:
    """État terminal d'un fichier capturé."""

    chemin: Path
    donnees: bytes
    sha256_reel: str
    sha256_annonce: str          # divergent si corruption injectée
    offset_reprise: int = 0      # offset exact de reprise (EXG-DEV-054)
    livree_completement: bool = False
    supprimee: bool = False
    interruption_a: int | None = field(default=None)  # injection one-shot


class FakeCaptureDevice:
    """Implémentation scriptable de ``CaptureDevice`` pour les tests.

    ``dossier`` : dossier d'images source rejoué depuis disque ; les
    fichiers sont consommés dans l'ordre lexicographique de leur nom,
    un par `shoot` (déterminisme total).
    """

    def __init__(
        self,
        dossier: Path | str,
        *,
        device_id: str = "fake-terminal-01",
        latence_tir_ms: float = 120.0,
        taille_chunk: int = 65536,
        temperature_c: float = 38.0,
        seuil_surchauffe_c: float = SEUIL_SURCHAUFFE_C,
        batterie_pct: float = 72.0,
        en_charge: bool = True,
        stockage_libre_mo: float = 48_000.0,
        version_app: str = "fake-capture-1.0.0",
        version_firmware: str = "fw-sim-0.0",
    ) -> None:
        self._dossier = Path(dossier)
        if not self._dossier.is_dir():
            raise ValueError(f"dossier introuvable : {self._dossier}")
        self._sources: list[Path] = sorted(
            (p for p in self._dossier.iterdir() if p.is_file()),
            key=lambda p: p.name,
        )
        if taille_chunk <= 0:
            raise ValueError("taille_chunk doit être > 0")
        self.device_id = device_id
        self._latence_tir_ms = float(latence_tir_ms)
        self._taille_chunk = taille_chunk
        self._temperature_c = float(temperature_c)
        self._seuil_surchauffe_c = float(seuil_surchauffe_c)
        self._batterie_pct = float(batterie_pct)
        self._en_charge = bool(en_charge)
        self._stockage_libre_mo = float(stockage_libre_mo)
        self._version_app = version_app
        self._version_firmware = version_firmware

        self._t_ms = 0
        self._arme = False
        self._ois_actif = False
        self._muet = False
        self._prochaine_source = 0
        self._compteur_images = 0
        self._images: dict[str, _ImageStockee] = {}
        self.journal: list[EntreeJournal] = []

    # ------------------------------------------------------------------
    # Pilotage : horloge logique
    # ------------------------------------------------------------------

    def advance_to(self, t_ms: int) -> None:
        """Avance l'horloge logique (monotone, jamais de temps réel)."""
        if not isinstance(t_ms, int) or isinstance(t_ms, bool):
            raise TypeError("t_ms doit être un int")
        if t_ms < self._t_ms:
            raise ValueError(
                f"horloge logique non monotone ({t_ms} < {self._t_ms})"
            )
        self._t_ms = t_ms

    # ------------------------------------------------------------------
    # Contrat CaptureDevice
    # ------------------------------------------------------------------

    def arm(self) -> Ready:
        if self._muet:
            self._noter(CategorieJournal.REFUS, "arm", "terminal_muet")
            raise DeviceUnavailable(
                "le terminal ne répond pas dans le délai d'armement "
                "(EXG-INF-015) ; vérifier la liaison USB"
            )
        if self._ois_actif:
            self._noter(CategorieJournal.REFUS, "arm", "ois_actif")
            raise ArmRefused(
                "ois_actif",
                "armement refusé : OIS actif — désactiver la "
                "stabilisation optique avant d'armer (EXG-DEV-002)",
            )
        if self._temperature_c > self._seuil_surchauffe_c:
            self._noter(
                CategorieJournal.REFUS,
                "arm",
                ("surchauffe", self._temperature_c, self._seuil_surchauffe_c),
            )
            raise ArmRefused(
                "surchauffe",
                f"armement refusé : température {self._temperature_c:.1f} °C "
                f"> seuil {self._seuil_surchauffe_c:.1f} °C — terminal retiré "
                "du cycle jusqu'à retour dans la plage (EXG-DEV-044)",
            )
        self._arme = True
        self._noter(CategorieJournal.COMMANDE, "arm", "ready")
        return Ready(
            device_id=self.device_id,
            horodatage_utc=horodatage_utc(self._t_ms),
            ois_actif=False,
        )

    def shoot(self, ordre: CaptureOrder) -> ShootAck:
        if not isinstance(ordre, CaptureOrder):
            raise TypeError("shoot attend un CaptureOrder")
        if not self._arme:
            self._noter(
                CategorieJournal.REFUS, "shoot", ordre.ordre_sequence_id
            )
            raise CaptureRefused(
                "capture refusée : terminal non armé — appeler arm() "
                "avant shoot()"
            )
        if self._prochaine_source >= len(self._sources):
            self._noter(
                CategorieJournal.REFUS, "shoot", "dossier_source_epuise"
            )
            raise CaptureRefused(
                "capture refusée : dossier source du fake épuisé "
                f"({len(self._sources)} fichiers rejoués)"
            )
        source = self._sources[self._prochaine_source]
        self._prochaine_source += 1
        self._compteur_images += 1
        image_id = f"img-{self._compteur_images:04d}"
        donnees = source.read_bytes()
        sha_reel = hashlib.sha256(donnees).hexdigest()
        self._images[image_id] = _ImageStockee(
            chemin=source,
            donnees=donnees,
            sha256_reel=sha_reel,
            sha256_annonce=sha_reel,
        )
        alerte = self._latence_tir_ms > SEUIL_ALERTE_LATENCE_MS
        self._noter(
            CategorieJournal.COMMANDE,
            "shoot",
            (
                image_id,
                ordre.ordre_sequence_id,
                ordre.module.value,
                ordre.modalite.value,
                ordre.index_phase,
                self._latence_tir_ms,
                alerte,
            ),
        )
        return ShootAck(
            image_id=image_id,
            ordre_sequence_id=ordre.ordre_sequence_id,
            horodatage_utc=horodatage_utc(self._t_ms),
            latence_ms=self._latence_tir_ms,
            alerte_latence=alerte,
        )

    def pull(self, image_id: str) -> FluxImage:
        image = self._exiger_image(image_id, commande="pull")
        if image.supprimee:
            self._noter(CategorieJournal.REFUS, "pull", (image_id, "supprimee"))
            raise ImageSupprimee(
                f"pull({image_id!r}) impossible : fichier supprimé du "
                "terminal après confirme_integrite — l'original est "
                "désormais côté serveur (EXG-INF-018)"
            )
        offset_depart = image.offset_reprise
        interruption_a = image.interruption_a
        image.interruption_a = None  # injection one-shot, consommée

        def _sur_interruption(offset: int) -> None:
            image.offset_reprise = offset
            self._noter(
                CategorieJournal.FLUX,
                "pull_interrompu",
                (image_id, offset),
            )

        def _sur_fin() -> None:
            image.offset_reprise = 0  # rejouable depuis le début
            image.livree_completement = True
            self._noter(
                CategorieJournal.FLUX,
                "pull_termine",
                (image_id, len(image.donnees)),
            )

        self._noter(
            CategorieJournal.COMMANDE, "pull", (image_id, offset_depart)
        )
        return FluxImage(
            image_id,
            image.donnees,
            image.sha256_annonce,
            offset_depart=offset_depart,
            taille_chunk=self._taille_chunk,
            interruption_a=interruption_a,
            on_interruption=_sur_interruption,
            on_fin=_sur_fin,
        )

    def telemetry(self) -> Telemetrie:
        self._noter(CategorieJournal.COMMANDE, "telemetry", None)
        return Telemetrie(
            device_id=self.device_id,
            horodatage_utc=horodatage_utc(self._t_ms),
            temperature_c=self._temperature_c,
            batterie_pct=self._batterie_pct,
            en_charge=self._en_charge,
            stockage_libre_mo=self._stockage_libre_mo,
            version_app=self._version_app,
            version_firmware=self._version_firmware,
        )

    # ------------------------------------------------------------------
    # API serveur : confirmation d'intégrité (EXG-INF-018)
    # ------------------------------------------------------------------

    def confirme_integrite(self, image_id: str) -> None:
        """Le serveur a revérifié le sha256 : le terminal peut supprimer
        SON exemplaire. Seule voie de suppression (EXG-INF-018)."""
        image = self._exiger_image(image_id, commande="confirme_integrite")
        if image.supprimee:
            self._noter(
                CategorieJournal.REFUS,
                "confirme_integrite",
                (image_id, "deja_supprimee"),
            )
            raise ImageSupprimee(
                f"confirme_integrite({image_id!r}) : fichier déjà supprimé"
            )
        if not image.livree_completement:
            self._noter(
                CategorieJournal.REFUS,
                "confirme_integrite",
                (image_id, "livraison_incomplete"),
            )
            raise IntegriteNonEtablie(
                f"confirme_integrite({image_id!r}) refusé : le fichier "
                "n'a jamais été livré en entier — supprimer maintenant "
                "serait une perte (EXG-INF-018)"
            )
        image.supprimee = True
        image.donnees = b""
        self._noter(
            CategorieJournal.COMMANDE, "confirme_integrite", (image_id,)
        )

    # ------------------------------------------------------------------
    # Injections
    # ------------------------------------------------------------------

    def injecter_latence(self, latence_ms: float) -> None:
        """Latence simulée du déclenchement (EXG-DEV-024)."""
        if latence_ms < 0:
            raise ValueError("latence_ms doit être ≥ 0")
        self._latence_tir_ms = float(latence_ms)
        self._noter(CategorieJournal.INJECTION, "latence", (latence_ms,))

    def injecter_ois(self, actif: bool = True) -> None:
        """OIS actif → l'armement refuse (EXG-DEV-002)."""
        self._ois_actif = bool(actif)
        self._noter(CategorieJournal.INJECTION, "ois", (bool(actif),))

    def injecter_surchauffe(self, temperature_c: float) -> None:
        """Température au-dessus du seuil : retrait immédiat du cycle
        (désarmement) tant que la plage n'est pas retrouvée
        (EXG-DEV-044)."""
        self._temperature_c = float(temperature_c)
        self._noter(
            CategorieJournal.INJECTION, "surchauffe", (float(temperature_c),)
        )
        if self._temperature_c > self._seuil_surchauffe_c and self._arme:
            self._arme = False
            self._noter(
                CategorieJournal.FLUX,
                "retrait_du_cycle",
                (self._temperature_c, self._seuil_surchauffe_c),
            )

    def retablir_temperature(self, temperature_c: float = 38.0) -> None:
        """Retour dans la plage : réintégration possible via `arm`."""
        if temperature_c > self._seuil_surchauffe_c:
            raise ValueError(
                "retablir_temperature attend une température ≤ seuil"
            )
        self._temperature_c = float(temperature_c)
        self._noter(
            CategorieJournal.INJECTION,
            "retour_temperature",
            (float(temperature_c),),
        )

    def injecter_interruption_pull(self, image_id: str, apres_octets: int) -> None:
        """Le prochain `pull` de ``image_id`` s'interrompt à l'offset
        absolu EXACT ``apres_octets`` (EXG-DEV-054)."""
        image = self._exiger_image(
            image_id, commande="injecter_interruption_pull"
        )
        if not 0 <= apres_octets < len(image.donnees):
            raise ValueError(
                f"apres_octets doit être dans [0, {len(image.donnees)}[ : "
                f"une coupure à {apres_octets} octets sur un fichier de "
                f"{len(image.donnees)} octets ne se déclencherait jamais "
                "(l'injection one-shot serait consommée sans effet)"
            )
        image.interruption_a = apres_octets
        self._noter(
            CategorieJournal.INJECTION,
            "interruption_pull",
            (image_id, apres_octets),
        )

    def injecter_corruption(self, image_id: str) -> None:
        """Le sha256 annoncé par le terminal diverge des octets
        réellement livrés (EXG-INF-017)."""
        image = self._exiger_image(image_id, commande="injecter_corruption")
        image.sha256_annonce = hashlib.sha256(
            image.donnees + b"\x00corruption-injectee"
        ).hexdigest()
        self._noter(CategorieJournal.INJECTION, "corruption", (image_id,))

    def injecter_terminal_muet(self, muet: bool = True) -> None:
        """`arm` → ``DeviceUnavailable`` (EXG-INF-015)."""
        self._muet = bool(muet)
        self._noter(CategorieJournal.INJECTION, "terminal_muet", (bool(muet),))

    # ------------------------------------------------------------------
    # Interne
    # ------------------------------------------------------------------

    def _exiger_image(self, image_id: str, *, commande: str) -> _ImageStockee:
        image = self._images.get(image_id)
        if image is None:
            self._noter(
                CategorieJournal.REFUS, commande, (image_id, "inconnue")
            )
            raise ImageInconnue(
                f"{commande}({image_id!r}) : identifiant jamais produit "
                "par shoot() sur ce terminal"
            )
        return image

    def _noter(
        self,
        categorie: CategorieJournal,
        action: str,
        detail: tuple | str | None,
    ) -> None:
        self.journal.append(
            EntreeJournal(
                t_ms=self._t_ms,
                categorie=categorie,
                action=action,
                detail=detail,
            )
        )

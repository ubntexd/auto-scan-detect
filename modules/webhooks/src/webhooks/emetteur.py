"""Émetteur de webhooks — signature HMAC-SHA256, retentatives exponentielles.

Stdlib pur (``hmac``, ``hashlib``, ``json``), horloge STRICTEMENT logique :
une tentative n'a lieu que pendant ``emettre``, ``tick`` ou ``rejouer``.
Les retentatives sont exécutées à leurs instants EXACTS d'échéance : si
``tick`` saute au-delà de plusieurs échéances, chaque tentative est datée
de son échéance planifiée, pas de l'instant du tick (déterminisme, §3).

Aucune perte silencieuse : chaque événement émis reste consultable
(``evenements``, ``file``, ``journal``, ``alertes``) quel que soit son sort.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Mapping

from .catalogue import TYPE_ALERTE_ECHEC, StatutLivraison, TypeEvenementWebhook
from .modeles import (
    EN_TETE_SIGNATURE,
    Alerte,
    ConfigWebhooks,
    EntreeFile,
    ErreurEvenementInconnu,
    ErreurIdDuplique,
    ErreurRejeuEnCours,
    ErreurTypeInconnu,
    Evenement,
    Horloge,
    ReponseLivraison,
    TentativeLivraison,
    Transport,
    horodatage_utc,
)


def corps_canonique(evenement: Evenement) -> bytes:
    """Corps JSON canonique du webhook (EXG-RT-010).

    Clés triées, séparateurs compacts, UTF-8 : le destinataire peut
    recalculer la signature à l'octet près.
    """
    charge = {
        "id": evenement.id,
        "type": evenement.type.value,
        "date": evenement.date,
        "dossier_id": evenement.dossier_id,
        "numero_tentative": evenement.numero_tentative,
        "statut": evenement.statut.value,
        "donnees": dict(evenement.donnees),
    }
    return json.dumps(
        charge, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def signer(secret: str, corps: bytes) -> str:
    """Signature HMAC-SHA256 hexadécimale du corps, préfixée ``sha256=``."""
    empreinte = hmac.new(secret.encode("utf-8"), corps, hashlib.sha256)
    return "sha256=" + empreinte.hexdigest()


class _EtatEvenement:
    """État interne d'un événement suivi par l'émetteur."""

    __slots__ = ("evenement", "tentatives_cycle", "echeance_ms", "seq")

    def __init__(self, evenement: Evenement) -> None:
        self.evenement = evenement
        self.tentatives_cycle = 0       # tentatives du cycle courant (émission ou rejeu)
        self.echeance_ms: int | None = None  # prochaine tentative planifiée
        self.seq = 0                    # ordre d'insertion dans la file (stabilité)


class Emetteur:
    """Livraison des webhooks §35.2 (EXG-RT-010, EXG-RT-011, EXG-RT-012)."""

    def __init__(
        self, transport: Transport, config: ConfigWebhooks, horloge: Horloge
    ) -> None:
        if not isinstance(config, ConfigWebhooks):
            raise TypeError("config doit être un ConfigWebhooks")
        self._transport = transport
        self._config = config
        self._horloge = horloge
        self._etats: dict[str, _EtatEvenement] = {}
        self._journal: list[TentativeLivraison] = []
        self._alertes: list[Alerte] = []
        self._seq = 0

    # ------------------------------------------------------------------ API

    def emettre(self, evenement: Evenement) -> Evenement:
        """Émet un événement : première tentative immédiate (horloge logique)."""
        if not isinstance(evenement, Evenement):
            raise TypeError("evenement doit être un Evenement")
        if not isinstance(evenement.type, TypeEvenementWebhook):
            raise ErreurTypeInconnu(
                f"type hors catalogue §35.2 : {evenement.type!r}"
            )
        if not evenement.id or not isinstance(evenement.id, str):
            raise ErreurIdDuplique("id d'événement vide ou non textuel")
        if evenement.id in self._etats:
            raise ErreurIdDuplique(
                f"événement déjà émis avec l'id {evenement.id!r} (id unique exigé)"
            )
        evenement.date = horodatage_utc(self._horloge.t_ms)
        evenement.numero_tentative = 0
        evenement.statut = StatutLivraison.EN_ATTENTE
        etat = _EtatEvenement(evenement)
        self._etats[evenement.id] = etat
        self._tenter(etat, self._horloge.t_ms)
        return evenement

    def tick(self, t_ms: int) -> None:
        """Avance l'horloge logique et exécute les tentatives échues.

        Chaque tentative est exécutée à son instant EXACT d'échéance.
        """
        self._horloge.avancer(t_ms)
        while True:
            dues = [
                e
                for e in self._etats.values()
                if e.echeance_ms is not None and e.echeance_ms <= t_ms
            ]
            if not dues:
                return
            etat = min(dues, key=lambda e: (e.echeance_ms, e.seq))
            instant = etat.echeance_ms
            assert instant is not None
            etat.echeance_ms = None
            self._tenter(etat, instant)

    def rejouer(self, evenement_id: str) -> Evenement:
        """Rejoue un événement déjà émis (EXG-RT-012).

        L'id est conservé, la tentative est numérotée à la suite ; un
        nouveau cycle de retentatives (jusqu'à ``max_tentatives``) démarre.
        """
        etat = self._etats.get(evenement_id)
        if etat is None:
            raise ErreurEvenementInconnu(
                f"aucun événement émis avec l'id {evenement_id!r} — "
                "le rejeu exige l'identifiant d'un événement déjà émis"
            )
        if etat.echeance_ms is not None:
            raise ErreurRejeuEnCours(
                f"l'événement {evenement_id!r} est encore dans la file "
                "(retentative planifiée) : rejeu refusé pour éviter un doublon"
            )
        etat.tentatives_cycle = 0
        etat.evenement.statut = StatutLivraison.EN_ATTENTE
        self._tenter(etat, self._horloge.t_ms)
        return etat.evenement

    # ------------------------------------------------------- consultation

    def evenements(self) -> tuple[Evenement, ...]:
        """Tous les événements émis, quel que soit leur statut."""
        return tuple(e.evenement for e in self._etats.values())

    def evenement(self, evenement_id: str) -> Evenement:
        etat = self._etats.get(evenement_id)
        if etat is None:
            raise ErreurEvenementInconnu(
                f"aucun événement émis avec l'id {evenement_id!r}"
            )
        return etat.evenement

    def file(self) -> tuple[EntreeFile, ...]:
        """File consultable : retentatives planifiées, échéances exactes."""
        en_attente = [
            e for e in self._etats.values() if e.echeance_ms is not None
        ]
        en_attente.sort(key=lambda e: (e.echeance_ms, e.seq))
        return tuple(
            EntreeFile(
                evenement_id=e.evenement.id,
                prochaine_tentative=e.evenement.numero_tentative + 1,
                echeance_ms=e.echeance_ms,  # type: ignore[arg-type]
            )
            for e in en_attente
        )

    def journal(self) -> tuple[TentativeLivraison, ...]:
        """Journal exhaustif des tentatives (aucune perte silencieuse)."""
        return tuple(self._journal)

    def alertes(self) -> tuple[Alerte, ...]:
        """Alertes ``webhook.failed`` levées (EXG-RT-011)."""
        return tuple(self._alertes)

    # ------------------------------------------------------------ interne

    def _tenter(self, etat: _EtatEvenement, instant_ms: int) -> None:
        ev = etat.evenement
        ev.numero_tentative += 1
        etat.tentatives_cycle += 1
        corps = corps_canonique(ev)
        en_tetes = {
            "Content-Type": "application/json; charset=utf-8",
            EN_TETE_SIGNATURE: signer(self._config.secret, corps),
            "X-Autoscan-Evenement-Id": ev.id,
            "X-Autoscan-Type": ev.type.value,
            "X-Autoscan-Tentative": str(ev.numero_tentative),
        }
        try:
            reponse = self._transport.livrer(self._config.cible, corps, en_tetes)
        except Exception as exc:  # jamais de perte silencieuse
            reponse = ReponseLivraison(
                succes=False, code=0, detail=f"exception transport: {exc}"
            )
        if not isinstance(reponse, ReponseLivraison):
            reponse = ReponseLivraison(
                succes=False, code=0, detail="réponse transport invalide"
            )
        self._journal.append(
            TentativeLivraison(
                evenement_id=ev.id,
                numero_tentative=ev.numero_tentative,
                instant_ms=instant_ms,
                succes=reponse.succes,
                code=reponse.code,
                detail=reponse.detail,
            )
        )
        if reponse.succes:
            ev.statut = StatutLivraison.LIVRE
            etat.echeance_ms = None
            return
        if etat.tentatives_cycle >= self._config.max_tentatives:
            ev.statut = StatutLivraison.ECHEC_DEFINITIF
            etat.echeance_ms = None
            self._alertes.append(
                Alerte(
                    type=TYPE_ALERTE_ECHEC,
                    evenement_id=ev.id,
                    date=horodatage_utc(self._horloge.t_ms),
                    detail=(
                        f"échec définitif après {etat.tentatives_cycle} "
                        f"tentatives (max_tentatives={self._config.max_tentatives}) : "
                        f"{reponse.detail or 'livraison refusée'}"
                    ),
                )
            )
            return
        # Temporisation EXPONENTIELLE : délai = base * facteur**(k-1) où k
        # est le numéro de la retentative dans le cycle courant (EXG-RT-011).
        delai = self._config.base_ms * self._config.facteur ** (
            etat.tentatives_cycle - 1
        )
        ev.statut = StatutLivraison.RETENTATIVE
        self._seq += 1
        etat.seq = self._seq
        etat.echeance_ms = instant_ms + delai

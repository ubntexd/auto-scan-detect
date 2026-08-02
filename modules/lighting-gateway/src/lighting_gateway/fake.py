"""`FakeLightingController` — implémentation simulée en horloge logique.

Aucun matériel, aucune horloge murale, aucun aléa : le temps est un
compteur logique en millisecondes piloté par `advance_to` et consommé
par les commutations (déterminisme total).

Injections (exigées par le contrat) :

- latence de commutation : ``latence_ms`` (constructeur), ≤ 50 ms
  nominal (EXG-ECL-003) ;
- échec de confirmation : `injecter_echec_confirmation` → les N
  prochains `set_pattern` lèvent `PatternFault` SANS émettre de
  `PatternConfirmed` (EXG-DEV-022 / EXG-ECL-004) ;
- panneau défaillant : `panne_panneau` (LED défaillantes) → les
  modalités qui en dépendent deviennent indisponibles (§25).

Sémantique de commutation :

- un `set_pattern` du motif DÉJÀ affiché est une re-confirmation de
  stabilité : durée logique nulle, mais confirmation explicite quand
  même (EXG-ECL-004 : confirmation avant CHAQUE acquisition) ;
- après un échec de confirmation, l'état d'éclairage est réputé
  inconnu : le motif actif est invalidé (jamais de confirmation
  silencieusement fausse).

Compteur d'heures (EXG-ECL-007) : les panneaux sollicités par le motif
actif cumulent le temps logique écoulé ; la fenêtre de commutation est
imputée aux panneaux du motif cible.
"""

from __future__ import annotations

from .etats import EtatPanneau, EtatPanneaux, PatternConfirmed, PatternFault
from .motifs import Modalite, PANNEAUX_PAR_MODALITE, Panneau, Pattern

#: Latence de commutation nominale (ms logiques), ≤ 50 (EXG-ECL-003).
LATENCE_NOMINALE_MS = 20


class FakeLightingController:
    """Contrôleur d'éclairage simulé (contrat `LightingController`)."""

    def __init__(self, latence_ms: int = LATENCE_NOMINALE_MS) -> None:
        if not isinstance(latence_ms, int) or isinstance(latence_ms, bool):
            raise ValueError(f"latence_ms doit être un entier : {latence_ms!r}")
        if latence_ms < 0:
            raise ValueError(f"latence_ms négative : {latence_ms}")
        self._latence_ms = latence_ms
        self._t_ms = 0
        self._pattern_actif: Pattern | None = None
        self._leds_defaillantes: dict[Panneau, int] = {}
        self._heures_ms: dict[Panneau, int] = {p: 0 for p in Panneau}
        self._echecs_confirmation = 0
        #: Journal des confirmations et fautes, dans l'ordre :
        #: ("confirmation", t_ms, pattern, deja_stable) |
        #: ("faute", t_ms, pattern, raison).
        self.journal: list[tuple] = []

    # ------------------------------------------------------------------
    # Horloge logique
    # ------------------------------------------------------------------
    @property
    def t_ms(self) -> int:
        return self._t_ms

    def advance_to(self, t_ms: int) -> None:
        """Avance l'horloge logique (monotone au sens large)."""
        if t_ms < self._t_ms:
            raise ValueError(
                f"horloge non monotone : {t_ms} < {self._t_ms}"
            )
        panneaux = (
            self._pattern_actif.panneaux if self._pattern_actif is not None else ()
        )
        self._avancer(t_ms, panneaux)

    def _avancer(self, t_ms: int, panneaux) -> None:
        delta = t_ms - self._t_ms
        for panneau in panneaux:
            self._heures_ms[panneau] += delta
        self._t_ms = t_ms

    # ------------------------------------------------------------------
    # Injections
    # ------------------------------------------------------------------
    def panne_panneau(self, panneau: Panneau, leds_defaillantes: int = 1) -> None:
        """Met un panneau en défaut (autodiagnostic : LED défaillantes)."""
        if not isinstance(panneau, Panneau):
            raise ValueError(f"panneau invalide : {panneau!r}")
        if leds_defaillantes < 1:
            raise ValueError(
                f"un défaut compte au moins 1 LED : {leds_defaillantes}"
            )
        self._leds_defaillantes[panneau] = leds_defaillantes

    def reparer_panneau(self, panneau: Panneau) -> None:
        """Lève le défaut d'un panneau."""
        self._leds_defaillantes.pop(panneau, None)

    def injecter_echec_confirmation(self, n: int = 1) -> None:
        """Les ``n`` prochains `set_pattern` échouent en confirmation."""
        if n < 1:
            raise ValueError(f"n doit être ≥ 1 : {n}")
        self._echecs_confirmation += n

    # ------------------------------------------------------------------
    # Contrat LightingController
    # ------------------------------------------------------------------
    def set_pattern(self, p: Pattern) -> PatternConfirmed:
        if not isinstance(p, Pattern):
            raise ValueError(f"Pattern attendu : {p!r}")
        indisponibles = self._modalites_indisponibles()
        if p.modalite in indisponibles:
            self.journal.append(("faute", self._t_ms, p, "panneau_en_defaut"))
            raise PatternFault(p, "panneau_en_defaut", indisponibles)

        deja_stable = p == self._pattern_actif
        duree = 0 if deja_stable else self._latence_ms
        self._avancer(self._t_ms + duree, p.panneaux)

        if self._echecs_confirmation > 0:
            self._echecs_confirmation -= 1
            # État effectif inconnu : le motif actif est invalidé, aucune
            # confirmation n'est émise (EXG-DEV-022 / EXG-ECL-004).
            self._pattern_actif = None
            self.journal.append(("faute", self._t_ms, p, "echec_confirmation"))
            raise PatternFault(p, "echec_confirmation", indisponibles)

        self._pattern_actif = p
        confirmation = PatternConfirmed(pattern=p, t_ms=self._t_ms)
        self.journal.append(("confirmation", self._t_ms, p, deja_stable))
        return confirmation

    def status(self) -> EtatPanneaux:
        return EtatPanneaux(
            t_ms=self._t_ms,
            panneaux={
                panneau: EtatPanneau(
                    panneau=panneau,
                    en_defaut=panneau in self._leds_defaillantes,
                    leds_defaillantes=self._leds_defaillantes.get(panneau, 0),
                    heures_ms=self._heures_ms[panneau],
                )
                for panneau in Panneau
            },
        )

    # ------------------------------------------------------------------
    def _modalites_indisponibles(self) -> tuple[Modalite, ...]:
        defauts = self._leds_defaillantes.keys()
        return tuple(
            m for m in Modalite if PANNEAUX_PAR_MODALITE[m] & defauts
        )

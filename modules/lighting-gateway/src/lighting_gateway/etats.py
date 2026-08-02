"""États, confirmations et fautes du contrôleur d'éclairage.

- `PatternConfirmed` : SEULE preuve qu'un motif est effectivement
  affiché et stabilisé (EXG-DEV-022 / EXG-ECL-004 : aucune acquisition
  en boucle ouverte, jamais de confirmation silencieusement fausse).
- `PatternFault` : échec de commutation ou panneau en défaut ; porte la
  liste des modalités indisponibles (mode dégradé §25).
- `EtatPanneaux` / `EtatPanneau` : autodiagnostic par panneau — LED
  défaillantes, compteur d'heures logique (EXG-ECL-007).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from .motifs import Modalite, PANNEAUX_PAR_MODALITE, Panneau, Pattern

#: Millisecondes logiques par heure de compteur.
MS_PAR_HEURE = 3_600_000


@dataclass(frozen=True, slots=True)
class PatternConfirmed:
    """Confirmation d'un motif effectivement affiché et stabilisé.

    ``t_ms`` : horodatage logique de la confirmation (fin de
    stabilisation), postérieur ou égal à la demande.
    """

    pattern: Pattern
    t_ms: int


class PatternFault(Exception):
    """Le motif demandé n'a PAS pu être confirmé.

    Aucune `PatternConfirmed` n'est émise ; l'état d'éclairage est
    réputé NON confirmé (aucune acquisition ne doit s'appuyer dessus).

    - ``pattern`` : motif demandé ;
    - ``raison`` : cause (``"panneau_en_defaut"``,
      ``"echec_confirmation"``) ;
    - ``modalites_indisponibles`` : toutes les modalités actuellement
      indisponibles compte tenu des panneaux en défaut (§25), triées.
    """

    def __init__(
        self,
        pattern: Pattern,
        raison: str,
        modalites_indisponibles: tuple[Modalite, ...] = (),
    ) -> None:
        self.pattern = pattern
        self.raison = raison
        self.modalites_indisponibles = modalites_indisponibles
        indispo = ", ".join(m.value for m in modalites_indisponibles) or "aucune"
        super().__init__(
            f"{pattern.modalite.value} non confirmé ({raison}) ; "
            f"modalités indisponibles : {indispo}"
        )


@dataclass(frozen=True, slots=True)
class EtatPanneau:
    """Autodiagnostic d'un panneau (EXG-ECL-007)."""

    panneau: Panneau
    en_defaut: bool
    leds_defaillantes: int
    heures_ms: int

    @property
    def heures(self) -> float:
        """Compteur d'heures de fonctionnement (heures logiques)."""
        return self.heures_ms / MS_PAR_HEURE


@dataclass(frozen=True, slots=True)
class EtatPanneaux:
    """Instantané de l'état de l'ensemble des panneaux."""

    t_ms: int
    panneaux: Mapping[Panneau, EtatPanneau] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "panneaux", MappingProxyType(dict(self.panneaux)))

    def panneaux_en_defaut(self) -> frozenset[Panneau]:
        return frozenset(p for p, e in self.panneaux.items() if e.en_defaut)

    def modalites_indisponibles(self) -> tuple[Modalite, ...]:
        """Modalités indisponibles car dépendant d'un panneau en défaut
        (mode dégradé §25), dans l'ordre de l'énumération du contrat."""
        defauts = self.panneaux_en_defaut()
        return tuple(
            m for m in Modalite if PANNEAUX_PAR_MODALITE[m] & defauts
        )

"""Événements remontés par le site (contrat `SiteIO` v1.0.0).

Dataclasses **gelées**, horodatées en horloge **logique** (``t_ms``).
Aucune notion de temps réel : ``t_ms`` est un entier de millisecondes
dans le référentiel du scénario rejoué.

EXG-CAP-001..005, EXG-CAP-006 (lumière ambiante), EXG-SEC-002 (l'arrêt
d'urgence est REMONTÉ par ``EmergencyStopActive``, jamais commandé),
EXG-CAP-020 (la barrière signale ses défauts : ``BarrierFault``).
"""

from __future__ import annotations

from dataclasses import dataclass

#: Précision maximale tolérée pour la mesure de position d'arrêt en X
#: (EXG-CAP-003 : « précision ≤ 20 mm »).
PRECISION_MAX_MM: float = 20.0


@dataclass(frozen=True, slots=True, kw_only=True)
class EvenementSite:
    """Base commune : horodatage logique en millisecondes."""

    t_ms: int = 0

    def __post_init__(self) -> None:
        if self.t_ms < 0:
            raise ValueError(f"t_ms doit être >= 0 (reçu {self.t_ms})")


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleApproaching(EvenementSite):
    """Détection d'approche en amont du portique (EXG-CAP-001)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleInZone(EvenementSite):
    """Présence détectée dans la zone de scan (EXG-CAP-002)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleStopped(EvenementSite):
    """Arrêt détecté ; position d'arrêt en X (EXG-CAP-002, EXG-CAP-003).

    ``x_mm`` : position d'arrêt dans le repère R0 (mm, signée).
    ``precision_mm`` : précision de la mesure ; bornée à 20 mm (EXG-CAP-003).
    """

    x_mm: float
    precision_mm: float = PRECISION_MAX_MM

    def __post_init__(self) -> None:
        EvenementSite.__post_init__(self)
        if not self.precision_mm > 0:
            raise ValueError(
                f"precision_mm doit être > 0 (reçu {self.precision_mm})"
            )
        if self.precision_mm > PRECISION_MAX_MM:
            raise ValueError(
                "EXG-CAP-003 : precision_mm doit être <= "
                f"{PRECISION_MAX_MM} mm (reçu {self.precision_mm})"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleLeft(EvenementSite):
    """Le véhicule a quitté la zone de scan."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SecondVehicleDetected(EvenementSite):
    """Second véhicule détecté dans la zone (EXG-CAP-004)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PersonInZone(EvenementSite):
    """Personne détectée dans la zone de scan (EXG-CAP-005)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class AmbientLight(EvenementSite):
    """Mesure de luminosité ambiante (EXG-CAP-006, EXG-PHY-032)."""

    lux: float
    contribution_pct: float

    def __post_init__(self) -> None:
        EvenementSite.__post_init__(self)
        if self.lux < 0:
            raise ValueError(f"lux doit être >= 0 (reçu {self.lux})")
        if not 0.0 <= self.contribution_pct <= 100.0:
            raise ValueError(
                "contribution_pct doit être dans [0, 100] "
                f"(reçu {self.contribution_pct})"
            )


@dataclass(frozen=True, slots=True, kw_only=True)
class EmergencyStopActive(EvenementSite):
    """État de l'arrêt d'urgence, REMONTÉ uniquement (EXG-SEC-002).

    L'AU est câblé hors logiciel ; ``actif=True`` signale son
    enclenchement, ``actif=False`` son relâchement. Aucune API ne permet
    de le commander, l'acquitter ou le neutraliser (EXG-GEN-014).
    """

    actif: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class BarrierFault(EvenementSite):
    """La barrière signale un défaut (EXG-CAP-020, alerte barrier.fault)."""


#: Événements qui traduisent un MOUVEMENT du véhicule suivi : leur
#: présence après un ``VehicleStopped`` infirme l'immobilité (EXG-CAP-002).
EVENEMENTS_MOUVEMENT: tuple[type[EvenementSite], ...] = (
    VehicleInZone,
    VehicleLeft,
)


def immobilite_confirmee(
    evenements: "list[EvenementSite] | tuple[EvenementSite, ...]",
    t_arret_ms: int,
    t_ms: int,
) -> bool:
    """Confirme l'immobilité (EXG-CAP-002) : un ``VehicleStopped`` à
    ``t_arret_ms`` suivi d'une absence d'événement de mouvement dans
    l'intervalle ``]t_arret_ms, t_ms]``.
    """
    if t_ms < t_arret_ms:
        raise ValueError("t_ms doit être >= t_arret_ms")
    arret_vu = any(
        isinstance(e, VehicleStopped) and e.t_ms == t_arret_ms
        for e in evenements
    )
    if not arret_vu:
        return False
    return not any(
        isinstance(e, EVENEMENTS_MOUVEMENT) and t_arret_ms < e.t_ms <= t_ms
        for e in evenements
    )

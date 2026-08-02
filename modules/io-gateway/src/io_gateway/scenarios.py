"""Scénarios de référence, rejouables à l'identique.

Le scénario nominal (approche → zone → stop(x=+60) → scan → sortie) et
les trois cas de recette §50.6 assignés à la MISSION : véhicule qui
repart en plein scan, deux véhicules dans la zone, personne dans la
zone. Toutes les valeurs sont en horloge logique (ms).
"""

from __future__ import annotations

from .evenements import (
    EvenementSite,
    PersonInZone,
    SecondVehicleDetected,
    VehicleApproaching,
    VehicleInZone,
    VehicleLeft,
    VehicleStopped,
)

Scenario = tuple[tuple[int, EvenementSite], ...]

#: Jalon logique : début de la fenêtre d'acquisition dans les scénarios.
T_DEBUT_SCAN_MS = 5_000
#: Jalon logique : fin de la fenêtre d'acquisition dans les scénarios.
T_FIN_SCAN_MS = 15_000


def scenario_nominal() -> Scenario:
    """Approche (t=0) → zone (t=2 s) → stop à x=+60 mm (t=4 s) →
    scan [5 s ; 15 s] → sortie (t=16 s)."""
    return (
        (0, VehicleApproaching()),
        (2_000, VehicleInZone()),
        (4_000, VehicleStopped(x_mm=60.0)),
        (16_000, VehicleLeft()),
    )


def scenario_depart_en_plein_scan() -> Scenario:
    """§50.6 — véhicule qui repart en cours de scan : le VehicleLeft
    survient DANS la fenêtre d'acquisition."""
    return (
        (0, VehicleApproaching()),
        (2_000, VehicleInZone()),
        (4_000, VehicleStopped(x_mm=60.0)),
        (8_000, VehicleLeft()),  # en plein scan
    )


def scenario_deux_vehicules() -> Scenario:
    """§50.6 — deux véhicules dans la zone (EXG-CAP-004)."""
    return (
        (0, VehicleApproaching()),
        (2_000, VehicleInZone()),
        (3_000, SecondVehicleDetected()),
    )


def scenario_personne_en_zone() -> Scenario:
    """§50.6 — présence humaine dans la zone pendant l'acquisition
    (EXG-CAP-005) : suspension du cycle attendue côté orchestrateur."""
    return (
        (0, VehicleApproaching()),
        (2_000, VehicleInZone()),
        (4_000, VehicleStopped(x_mm=60.0)),
        (7_500, PersonInZone()),  # pendant le scan
    )

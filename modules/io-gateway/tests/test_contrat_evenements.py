"""Contrat — flux d'événements : capteurs EXG-CAP-001..005, ordre,
unicité, rejeu déterministe (oracle §4.1 et §4.2)."""

from __future__ import annotations

import pytest

from conftest import consommer
from io_gateway.evenements import (
    PRECISION_MAX_MM,
    AmbientLight,
    EmergencyStopActive,
    EvenementSite,
    PersonInZone,
    SecondVehicleDetected,
    VehicleApproaching,
    VehicleInZone,
    VehicleLeft,
    VehicleStopped,
    immobilite_confirmee,
)


# ----------------------------------------------------------------------
# EXG-CAP-001 — détection d'approche
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-001")
def test_approche_delivree_a_l_horodatage_scripte(fabrique_site_io):
    io = fabrique_site_io([(1_500, VehicleApproaching())])
    io.advance_to(1_499)
    assert consommer(io) == []
    io.advance_to(1_500)
    [evt] = consommer(io)
    assert isinstance(evt, VehicleApproaching)
    assert evt.t_ms == 1_500


# ----------------------------------------------------------------------
# EXG-CAP-002 — présence + confirmation d'immobilité
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-002")
def test_presence_puis_immobilite_confirmee(fabrique_site_io):
    io = fabrique_site_io(
        [
            (2_000, VehicleInZone()),
            (4_000, VehicleStopped(x_mm=60.0)),
        ]
    )
    io.advance_to(12_000)
    evts = consommer(io)
    assert any(isinstance(e, VehicleInZone) for e in evts)
    # VehicleStopped à t=4000 puis AUCUN mouvement jusqu'à t=12000.
    assert immobilite_confirmee(evts, t_arret_ms=4_000, t_ms=12_000)


@pytest.mark.exigence("EXG-CAP-002")
def test_immobilite_infirmee_par_un_mouvement(fabrique_site_io):
    io = fabrique_site_io(
        [
            (4_000, VehicleStopped(x_mm=60.0)),
            (8_000, VehicleLeft()),
        ]
    )
    io.advance_to(12_000)
    evts = consommer(io)
    assert not immobilite_confirmee(evts, t_arret_ms=4_000, t_ms=12_000)


@pytest.mark.exigence("EXG-CAP-002")
def test_immobilite_infirmee_par_re_entree_en_zone(fabrique_site_io):
    # Ré-entrée en zone après l'arrêt (véhicule qui a bougé puis revient
    # dans le faisceau) : VehicleInZone est un événement de MOUVEMENT.
    io = fabrique_site_io(
        [
            (4_000, VehicleStopped(x_mm=60.0)),
            (9_000, VehicleInZone()),
        ]
    )
    io.advance_to(12_000)
    evts = consommer(io)
    assert not immobilite_confirmee(evts, t_arret_ms=4_000, t_ms=12_000)


@pytest.mark.exigence("EXG-CAP-002")
def test_immobilite_exige_un_arret_prealable():
    assert not immobilite_confirmee([], t_arret_ms=4_000, t_ms=12_000)
    with pytest.raises(ValueError):
        immobilite_confirmee([], t_arret_ms=4_000, t_ms=3_000)


# ----------------------------------------------------------------------
# EXG-CAP-003 — position d'arrêt en X, précision <= 20 mm
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-003")
def test_vehicle_stopped_porte_x_mm_et_precision(fabrique_site_io):
    io = fabrique_site_io(
        [(4_000, VehicleStopped(x_mm=-35.5, precision_mm=12.0))]
    )
    io.advance_to(4_000)
    [evt] = consommer(io)
    assert evt.x_mm == -35.5
    assert evt.precision_mm == 12.0
    assert evt.precision_mm <= PRECISION_MAX_MM


@pytest.mark.exigence("EXG-CAP-003")
def test_precision_par_defaut_est_la_borne_du_cdc():
    assert VehicleStopped(x_mm=0.0).precision_mm == PRECISION_MAX_MM == 20.0


@pytest.mark.exigence("EXG-CAP-003")
@pytest.mark.parametrize("precision", [20.1, 50.0, 0.0, -1.0])
def test_precision_hors_borne_refusee(precision):
    with pytest.raises(ValueError):
        VehicleStopped(x_mm=60.0, precision_mm=precision)


# ----------------------------------------------------------------------
# EXG-CAP-004 — second véhicule
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-004")
def test_second_vehicule_scriptable_et_delivre(fabrique_site_io):
    io = fabrique_site_io(
        [
            (2_000, VehicleInZone()),
            (3_000, SecondVehicleDetected()),
        ]
    )
    io.advance_to(3_000)
    evts = consommer(io)
    assert [type(e) for e in evts] == [VehicleInZone, SecondVehicleDetected]
    assert evts[1].t_ms == 3_000


# ----------------------------------------------------------------------
# EXG-CAP-005 — personne dans la zone pendant l'acquisition
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-005")
def test_personne_en_zone_delivree_pendant_le_scan(fabrique_site_io):
    io = fabrique_site_io(
        [
            (4_000, VehicleStopped(x_mm=60.0)),
            (7_500, PersonInZone()),
        ]
    )
    io.advance_to(7_500)
    evts = consommer(io)
    assert isinstance(evts[-1], PersonInZone)
    assert evts[-1].t_ms == 7_500


# ----------------------------------------------------------------------
# Oracle §4.2 — ordre garanti, une seule fois chacun
# ----------------------------------------------------------------------

SCENARIO_ORDRE = [
    (0, VehicleApproaching()),
    (2_000, VehicleInZone()),
    (2_000, AmbientLight(lux=12_000.0, contribution_pct=3.5)),
    (4_000, VehicleStopped(x_mm=60.0)),
    (9_000, EmergencyStopActive(actif=True)),
    (16_000, VehicleLeft()),
]


def test_advance_to_delivre_tout_jusqu_a_t_dans_l_ordre(fabrique_site_io):
    io = fabrique_site_io(SCENARIO_ORDRE)
    io.advance_to(4_000)
    evts = consommer(io)
    assert [type(e) for e in evts] == [
        VehicleApproaching,
        VehicleInZone,
        AmbientLight,
        VehicleStopped,
    ]
    assert [e.t_ms for e in evts] == [0, 2_000, 2_000, 4_000]


def test_chaque_evenement_delivre_une_seule_fois(fabrique_site_io):
    io = fabrique_site_io(SCENARIO_ORDRE)
    io.advance_to(4_000)
    premiers = consommer(io)
    assert consommer(io) == []  # relecture au même t : rien de neuf
    io.advance_to(20_000)
    suivants = consommer(io)
    assert [type(e) for e in suivants] == [EmergencyStopActive, VehicleLeft]
    assert len(premiers) + len(suivants) == len(SCENARIO_ORDRE)


def test_horloge_logique_monotone(fabrique_site_io):
    io = fabrique_site_io([])
    io.advance_to(5_000)
    io.advance_to(5_000)  # sur place : permis
    with pytest.raises(ValueError):
        io.advance_to(4_999)


def test_scenario_aux_horodatages_decroissants_refuse(fabrique_site_io):
    with pytest.raises(ValueError):
        fabrique_site_io(
            [(2_000, VehicleInZone()), (1_000, VehicleApproaching())]
        )


# ----------------------------------------------------------------------
# Oracle §4.1 — rejeu déterministe (deux instances, journaux identiques)
# ----------------------------------------------------------------------


def _rejouer(fabrique):
    io = fabrique(SCENARIO_ORDRE)
    for t in (2_000, 4_000, 9_000, 20_000):
        io.advance_to(t)
        consommer(io)
    return io.journal


def test_rejeu_deterministe_journaux_identiques(fabrique_site_io):
    assert _rejouer(fabrique_site_io) == _rejouer(fabrique_site_io)


# ----------------------------------------------------------------------
# Validation des dataclasses d'événements
# ----------------------------------------------------------------------


def test_evenements_geles():
    evt = VehicleStopped(x_mm=60.0)
    with pytest.raises(Exception):  # FrozenInstanceError
        evt.x_mm = 0.0


def test_horodatage_negatif_refuse():
    with pytest.raises(ValueError):
        VehicleApproaching(t_ms=-1)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"lux": -1.0, "contribution_pct": 10.0},
        {"lux": 100.0, "contribution_pct": -0.1},
        {"lux": 100.0, "contribution_pct": 100.1},
    ],
)
def test_ambient_light_bornes(kwargs):
    with pytest.raises(ValueError):
        AmbientLight(**kwargs)


def test_scenario_invalide_refuse(fabrique_site_io):
    with pytest.raises(TypeError):
        fabrique_site_io([(0, "pas_un_evenement")])
    with pytest.raises(TypeError):
        fabrique_site_io([("zero", VehicleInZone())])
    with pytest.raises(ValueError):
        fabrique_site_io([(-5, VehicleInZone())])


def test_tout_evenement_est_un_evenement_site():
    for e in (
        VehicleApproaching(),
        VehicleInZone(),
        VehicleStopped(x_mm=1.0),
        VehicleLeft(),
        SecondVehicleDetected(),
        PersonInZone(),
        AmbientLight(lux=1.0, contribution_pct=0.0),
        EmergencyStopActive(actif=False),
    ):
        assert isinstance(e, EvenementSite)

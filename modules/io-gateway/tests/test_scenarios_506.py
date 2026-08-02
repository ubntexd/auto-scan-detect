"""Oracle §4.3 — scénario nominal complet et les trois cas §50.6
assignés : départ en plein scan, deux véhicules, personne en zone.
Chaque rejeu est vérifié AU JOURNAL."""

from __future__ import annotations

import pytest

from conftest import consommer
from io_gateway.barriere import ActionBarriere, ReponseAutomate
from io_gateway.evenements import (
    PersonInZone,
    SecondVehicleDetected,
    VehicleApproaching,
    VehicleInZone,
    VehicleLeft,
    VehicleStopped,
    immobilite_confirmee,
)
from io_gateway.journal import CategorieJournal
from io_gateway.messages import MessageAfficheur
from io_gateway.scenarios import (
    T_DEBUT_SCAN_MS,
    T_FIN_SCAN_MS,
    scenario_depart_en_plein_scan,
    scenario_deux_vehicules,
    scenario_nominal,
    scenario_personne_en_zone,
)


def _evenements_du_journal(io):
    return [
        e.detail
        for e in io.journal
        if e.categorie is CategorieJournal.EVENEMENT_DELIVRE
    ]


def _commandes_du_journal(io):
    return [
        (e.t_ms, e.action, e.detail)
        for e in io.journal
        if e.categorie is CategorieJournal.COMMANDE
    ]


# ----------------------------------------------------------------------
# Scénario nominal : approche → zone → stop(x=+60) → scan → sortie
# ----------------------------------------------------------------------


def test_scenario_nominal_complet_verifie_au_journal(fabrique_site_io):
    io = fabrique_site_io(scenario_nominal())

    # Approche : la barrière est demandée en ouverture, guidage AVANCER.
    io.advance_to(0)
    [approche] = consommer(io)
    assert isinstance(approche, VehicleApproaching)
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.ACCEPTE
    io.display(MessageAfficheur.AVANCER)

    # Entrée en zone puis arrêt à x = +60 mm.
    io.advance_to(2_000)
    [en_zone] = consommer(io)
    assert isinstance(en_zone, VehicleInZone)
    io.display(MessageAfficheur.RALENTIR)

    io.advance_to(4_000)
    [arret] = consommer(io)
    assert isinstance(arret, VehicleStopped)
    assert arret.x_mm == 60.0
    io.display(MessageAfficheur.STOP)
    io.display(MessageAfficheur.MOTEUR_COUPE)

    # Fenêtre de scan : immobilité confirmée de bout en bout.
    io.advance_to(T_DEBUT_SCAN_MS)
    io.display(MessageAfficheur.SCAN_EN_COURS)
    io.advance_to(T_FIN_SCAN_MS)
    assert consommer(io) == []  # aucun mouvement pendant le scan
    io.beep()  # EXG-CAP-017 : fin d'acquisition
    io.display(MessageAfficheur.AVANCER_VERS_LAVAGE)

    # Sortie.
    io.advance_to(16_000)
    [sortie] = consommer(io)
    assert isinstance(sortie, VehicleLeft)

    # Vérification AU JOURNAL.
    evts = _evenements_du_journal(io)
    assert [type(e) for e in evts] == [
        VehicleApproaching,
        VehicleInZone,
        VehicleStopped,
        VehicleLeft,
    ]
    assert immobilite_confirmee(evts, t_arret_ms=4_000, t_ms=T_FIN_SCAN_MS)
    assert _commandes_du_journal(io) == [
        (0, "barrier_request", ("OPEN", "ACCEPTE")),
        (0, "display", "AVANCER"),
        (2_000, "display", "RALENTIR"),
        (4_000, "display", "STOP"),
        (4_000, "display", "MOTEUR_COUPE"),
        (T_DEBUT_SCAN_MS, "display", "SCAN_EN_COURS"),
        (T_FIN_SCAN_MS, "beep", None),
        (T_FIN_SCAN_MS, "display", "AVANCER_VERS_LAVAGE"),
    ]


# ----------------------------------------------------------------------
# §50.6 — véhicule qui repart en plein scan
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-002")
def test_506_depart_en_plein_scan(fabrique_site_io):
    io = fabrique_site_io(scenario_depart_en_plein_scan())
    io.advance_to(T_DEBUT_SCAN_MS)
    consommer(io)
    io.display(MessageAfficheur.SCAN_EN_COURS)

    io.advance_to(T_FIN_SCAN_MS)
    evts_scan = consommer(io)

    # Le départ survient DANS la fenêtre de scan et infirme l'immobilité.
    [depart] = [e for e in evts_scan if isinstance(e, VehicleLeft)]
    assert T_DEBUT_SCAN_MS < depart.t_ms < T_FIN_SCAN_MS
    journal_evts = _evenements_du_journal(io)
    assert not immobilite_confirmee(
        journal_evts, t_arret_ms=4_000, t_ms=T_FIN_SCAN_MS
    )
    # Réaction attendue côté guidage : repositionnement demandé.
    io.display(MessageAfficheur.REPOSITIONNEMENT_DEMANDE)
    assert _commandes_du_journal(io)[-1] == (
        T_FIN_SCAN_MS,
        "display",
        "REPOSITIONNEMENT_DEMANDE",
    )


# ----------------------------------------------------------------------
# §50.6 — deux véhicules dans la zone
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-004")
def test_506_deux_vehicules(fabrique_site_io):
    io = fabrique_site_io(scenario_deux_vehicules())
    io.advance_to(3_000)
    evts = consommer(io)
    assert [type(e) for e in evts] == [
        VehicleApproaching,
        VehicleInZone,
        SecondVehicleDetected,
    ]
    # Message de séparation (cf. matrice §20 : REPOSITION).
    io.display(MessageAfficheur.REPOSITIONNEMENT_DEMANDE)
    journal_evts = _evenements_du_journal(io)
    assert any(isinstance(e, SecondVehicleDetected) for e in journal_evts)
    assert _commandes_du_journal(io) == [
        (3_000, "display", "REPOSITIONNEMENT_DEMANDE")
    ]


# ----------------------------------------------------------------------
# §50.6 — personne dans la zone pendant l'acquisition
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-005")
def test_506_personne_en_zone(fabrique_site_io):
    io = fabrique_site_io(scenario_personne_en_zone())
    io.advance_to(T_DEBUT_SCAN_MS)
    consommer(io)
    io.display(MessageAfficheur.SCAN_EN_COURS)

    io.advance_to(8_000)
    evts = consommer(io)
    [personne] = [e for e in evts if isinstance(e, PersonInZone)]
    assert T_DEBUT_SCAN_MS < personne.t_ms  # pendant l'acquisition
    # Suspension du cycle (EXG-SEC-010) : consigne STOP, pas de beep.
    io.display(MessageAfficheur.STOP)

    journal_evts = _evenements_du_journal(io)
    assert any(isinstance(e, PersonInZone) for e in journal_evts)
    commandes = _commandes_du_journal(io)
    assert commandes[-1] == (8_000, "display", "STOP")
    assert all(action != "beep" for _, action, _ in commandes)

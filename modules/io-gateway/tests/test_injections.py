"""Injection de défauts scriptable : barrière en défaut, capteur muet.
Le journal trace les injections et les événements supprimés."""

from __future__ import annotations

import pytest

from conftest import consommer
from io_gateway.barriere import ActionBarriere, ReponseAutomate
from io_gateway.evenements import (
    VehicleApproaching,
    VehicleInZone,
    VehicleStopped,
)
from io_gateway.journal import CategorieJournal


@pytest.mark.exigence("EXG-CAP-021")
def test_injection_defaut_barriere(fabrique_site_io):
    io = fabrique_site_io([])
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.ACCEPTE
    io.injecter_defaut_barriere()
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.DEFAUT
    assert io.barrier_request(ActionBarriere.CLOSE) is ReponseAutomate.DEFAUT
    injections = [
        e for e in io.journal if e.categorie is CategorieJournal.INJECTION
    ]
    assert [e.action for e in injections] == ["defaut_barriere"]


@pytest.mark.exigence("EXG-CAP-021")
def test_reponse_scriptee_prioritaire_sur_le_defaut(fabrique_site_io):
    # La file de réponses scriptées prime : elle permet de simuler une
    # réparation ponctuelle malgré le défaut injecté.
    io = fabrique_site_io([], reponses_barriere=[ReponseAutomate.ACCEPTE])
    io.injecter_defaut_barriere()
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.ACCEPTE
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.DEFAUT


def test_capteur_muet_supprime_les_evenements_de_la_fenetre(
    fabrique_site_io,
):
    io = fabrique_site_io(
        [
            (0, VehicleApproaching()),
            (2_000, VehicleInZone()),
            (4_000, VehicleStopped(x_mm=60.0)),
        ]
    )
    io.injecter_capteur_muet(1_000, 3_000)
    io.advance_to(4_000)
    evts = consommer(io)
    # VehicleInZone (t=2000) tombe dans la fenêtre muette : supprimé.
    assert [type(e) for e in evts] == [VehicleApproaching, VehicleStopped]
    supprimes = [
        e
        for e in io.journal
        if e.categorie is CategorieJournal.EVENEMENT_SUPPRIME
    ]
    assert [e.action for e in supprimes] == ["VehicleInZone"]
    assert supprimes[0].t_ms == 2_000


def test_capteur_muet_sans_fin_jusqu_au_bout(fabrique_site_io):
    io = fabrique_site_io(
        [(0, VehicleApproaching()), (9_000, VehicleInZone())]
    )
    io.injecter_capteur_muet(5_000)  # muet jusqu'à la fin
    io.advance_to(100_000)
    evts = consommer(io)
    assert [type(e) for e in evts] == [VehicleApproaching]


def test_capteur_muet_fenetre_invalide(fabrique_site_io):
    io = fabrique_site_io([])
    with pytest.raises(ValueError):
        io.injecter_capteur_muet(5_000, 4_000)


def test_capteur_muet_fenetre_negative_refusee(fabrique_site_io):
    # Garde anti-collision de sentinelle : (t_debut=-5, t_fin=-1) doit
    # être REFUSÉ, pas interprété comme une fenêtre infinie.
    io = fabrique_site_io([(0, VehicleApproaching())])
    with pytest.raises(ValueError):
        io.injecter_capteur_muet(-5, -1)
    with pytest.raises(ValueError):
        io.injecter_capteur_muet(-1)
    io.advance_to(0)
    # Aucune fenêtre enregistrée : l'événement est bien délivré.
    assert [type(e) for e in consommer(io)] == [VehicleApproaching]


def test_capteur_muet_bornes_type_checkees(fabrique_site_io):
    io = fabrique_site_io([])
    with pytest.raises(TypeError):
        io.injecter_capteur_muet("0")
    with pytest.raises(TypeError):
        io.injecter_capteur_muet(0, "5000")
    with pytest.raises(TypeError):
        io.injecter_capteur_muet(True)


def test_injections_journalisees_avec_parametres(fabrique_site_io):
    io = fabrique_site_io([])
    io.advance_to(1_000)
    io.injecter_capteur_muet(2_000, 3_000)
    entree = io.journal[-1]
    assert entree.categorie is CategorieJournal.INJECTION
    assert entree.action == "capteur_muet"
    assert entree.detail == (2_000, 3_000)
    assert entree.t_ms == 1_000

"""Oracle §4.4 — test de surface d'API par introspection.

- AUCUNE méthode publique dont le nom évoque l'arrêt d'urgence en
  écriture (déclencher, acquitter, neutraliser) — EXG-GEN-014,
  EXG-SEC-002 : l'AU est câblé hors logiciel, seulement REMONTÉ.
- AUCUNE méthode d'actionnement direct de la barrière : la seule voie
  est `barrier_request`, qui transite par l'automate — EXG-CAP-021.
- Aucune dépendance au temps réel dans le paquet (horloge logique).
"""

from __future__ import annotations

import inspect

import pytest

import io_gateway
from io_gateway.fake import FakeSiteIO
from io_gateway.interface import SiteIO

CLASSES_SOUS_TEST = (SiteIO, FakeSiteIO)


def _membres_publics(cls):
    return [n for n in dir(cls) if not n.startswith("_")]


#: Fragments qui évoquent l'arrêt d'urgence — aucun membre public ne
#: doit en porter : l'AU n'apparaît que comme ÉVÉNEMENT remonté.
FRAGMENTS_AU = (
    "urgence",
    "emergency",
    "estop",
    "e_stop",
    "arret_urgence",
    "emergency_stop",
)

#: Verbes d'actionnement : interdits en combinaison avec la barrière.
VERBES_ACTIONNEMENT = (
    "open",
    "close",
    "ouvr",
    "ferm",
    "lever",
    "baisser",
    "monter",
    "descend",
    "raise",
    "lower",
    "actionn",
    "move",
    "set_",
)


@pytest.mark.exigence("EXG-CAP-021")
@pytest.mark.parametrize("cls", CLASSES_SOUS_TEST)
def test_aucun_actionnement_direct_de_la_barriere(cls):
    for nom in _membres_publics(cls):
        bas = nom.lower()
        if "barrier" in bas or "barriere" in bas:
            if nom == "barrier_request":
                continue  # unique voie, via l'automate
            assert not any(v in bas for v in VERBES_ACTIONNEMENT), (
                f"{cls.__name__}.{nom} ressemble à un actionnement direct "
                "de la barrière (EXG-CAP-021)"
            )


@pytest.mark.exigence("EXG-GEN-014")
@pytest.mark.exigence("EXG-CAP-021")
@pytest.mark.parametrize("cls", CLASSES_SOUS_TEST)
def test_aucune_methode_evoquant_l_arret_d_urgence(cls):
    # Plus strict que « en écriture » : AUCUN membre public ne mentionne
    # l'AU — il n'est remonté que par l'événement EmergencyStopActive.
    for nom in _membres_publics(cls):
        bas = nom.lower()
        assert not any(f in bas for f in FRAGMENTS_AU), (
            f"{cls.__name__}.{nom} évoque l'arrêt d'urgence "
            "(EXG-GEN-014 / EXG-SEC-002 : l'AU n'est jamais commandé)"
        )


def test_le_protocole_n_expose_que_les_quatre_commandes():
    attendus = {"evenements", "display", "barrier_request", "beep"}
    membres = {
        n
        for n in _membres_publics(SiteIO)
        if callable(getattr(SiteIO, n, None))
    }
    assert membres == attendus


def test_surface_publique_du_fake_maitrisee():
    # Toute méthode ajoutée au fake repasse par cette liste blanche :
    # une méthode d'actionnement ou d'AU ne peut pas s'y glisser.
    attendus = {
        # contrat SiteIO
        "evenements",
        "display",
        "barrier_request",
        "beep",
        # pilotage du fake (horloge logique + observation)
        "advance_to",
        "t_ms",
        "journal",
        # injection de défauts scriptable
        "injecter_defaut_barriere",
        "injecter_capteur_muet",
    }
    assert set(_membres_publics(FakeSiteIO)) == attendus


def test_aucune_dependance_au_temps_reel():
    interdits = ("time", "threading", "asyncio", "random", "sched")
    import io_gateway.barriere
    import io_gateway.evenements
    import io_gateway.fake
    import io_gateway.interface
    import io_gateway.journal
    import io_gateway.messages
    import io_gateway.scenarios

    modules = [
        io_gateway,
        io_gateway.barriere,
        io_gateway.evenements,
        io_gateway.fake,
        io_gateway.interface,
        io_gateway.journal,
        io_gateway.messages,
        io_gateway.scenarios,
    ]
    for module in modules:
        source = inspect.getsource(module)
        for interdit in interdits:
            assert f"import {interdit}" not in source, (
                f"{module.__name__} importe {interdit} : "
                "horloge STRICTEMENT logique exigée"
            )

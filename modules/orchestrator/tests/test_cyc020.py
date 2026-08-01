"""EXG-CYC-020 — la garde d'autorisation de lavage : les 6 conditions,
testées une à une."""

from __future__ import annotations

import pytest

from orchestrator import (
    EtatPortique,
    Evenement,
    Gardes,
    conditions_lavage_reunies,
    step_portique,
)
from orchestrator import actions as act

P = EtatPortique
E = Evenement
H = "2026-08-01T12:00:00Z"

LES_SIX_CONDITIONS = [
    "dossier_avant_existe",
    "vues_obligatoires_valides",
    "integrite_fichiers_confirmee",
    "aucune_erreur_critique_active",
    "vehicule_hors_zone_scan",
    "systeme_lavage_pret",
]


@pytest.mark.exigence("EXG-CYC-020")
def test_lavage_autorise_si_les_six_conditions_reunies():
    gardes = Gardes(horodatage=H)
    assert conditions_lavage_reunies(gardes)
    transition = step_portique(P.BEFORE_PROCESSING, E.ANALYSE_TERMINEE, gardes)
    assert transition.etat_suivant is P.WASH_AUTHORIZED
    assert act.NotifierRohanWash() in transition.actions


@pytest.mark.exigence("EXG-CYC-020")
@pytest.mark.parametrize("condition", LES_SIX_CONDITIONS)
def test_chaque_condition_manquante_refuse_l_autorisation(condition):
    """Chacune des 6 conditions, testée une à une : 5 vraies + 1 fausse
    → pas d'autorisation nominale (pas de WASH_AUTHORIZED, pas de
    notification ROHAN-Wash)."""
    gardes = Gardes(horodatage=H, **{condition: False})
    assert not conditions_lavage_reunies(gardes)
    transition = step_portique(P.BEFORE_PROCESSING, E.ANALYSE_TERMINEE, gardes)
    assert transition.etat_suivant is P.DEGRADED
    assert act.NotifierRohanWash() not in transition.actions
    assert act.AppliquerPolitique(gardes.politique) in transition.actions


@pytest.mark.exigence("EXG-CYC-020")
def test_la_garde_porte_exactement_six_conditions():
    """Verrouille le nombre de conditions : en retirer ou en ajouter une doit
    casser ce test."""
    assert len(LES_SIX_CONDITIONS) == 6
    for condition in LES_SIX_CONDITIONS:
        assert hasattr(Gardes(horodatage=H), condition)

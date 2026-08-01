"""EXG-CYC-021 — comportement piloté par PolitiqueDefaillance (BLOCK,
DEGRADED, BYPASS) et EXG-CYC-030 — déclaration explicite de tout passage en
mode dégradé."""

from __future__ import annotations

import pytest

from orchestrator import (
    EtatPortique,
    Evenement,
    Gardes,
    PAIRES_LEGALES_PORTIQUE,
    PolitiqueDefaillance,
    step_portique,
)
from orchestrator import actions as act

P = EtatPortique
E = Evenement
H = "2026-08-01T12:00:00Z"


def _conditions_ko(politique: PolitiqueDefaillance) -> Gardes:
    return Gardes(horodatage=H, systeme_lavage_pret=False, politique=politique)


@pytest.mark.exigence("EXG-CYC-021")
def test_politique_block_refuse_le_lavage():
    transition = step_portique(
        P.BEFORE_PROCESSING, E.ANALYSE_TERMINEE, _conditions_ko(PolitiqueDefaillance.BLOCK)
    )
    assert transition.etat_suivant is P.DEGRADED
    types = {type(a) for a in transition.actions}
    assert act.RefuserLavage in types
    assert act.AppliquerPolitique(PolitiqueDefaillance.BLOCK) in transition.actions
    # aucune forme d'autorisation
    assert act.AutoriserLavageInspectionPartielle not in types
    assert act.AutoriserLavageSansInspection not in types
    assert act.NotifierRohanWash not in types


@pytest.mark.exigence("EXG-CYC-021")
def test_politique_degraded_autorise_avec_inspection_partielle():
    transition = step_portique(
        P.BEFORE_PROCESSING, E.ANALYSE_TERMINEE, _conditions_ko(PolitiqueDefaillance.DEGRADED)
    )
    assert transition.etat_suivant is P.DEGRADED
    types = {type(a) for a in transition.actions}
    assert act.AutoriserLavageInspectionPartielle in types
    assert act.MarquerInspectionPartielle in types
    assert act.AppliquerPolitique(PolitiqueDefaillance.DEGRADED) in transition.actions
    assert act.RefuserLavage not in types
    # jamais de rapport certifié en mode dégradé : aucune génération de rapport
    assert act.GenererRapport not in types
    assert act.EmettreVerdict not in types


@pytest.mark.exigence("EXG-CYC-021")
def test_politique_bypass_autorise_sans_inspection_et_journalise():
    transition = step_portique(
        P.BEFORE_PROCESSING, E.ANALYSE_TERMINEE, _conditions_ko(PolitiqueDefaillance.BYPASS)
    )
    assert transition.etat_suivant is P.DEGRADED
    types = {type(a) for a in transition.actions}
    assert act.AutoriserLavageSansInspection in types
    assert act.JournaliserBypass in types
    assert act.AppliquerPolitique(PolitiqueDefaillance.BYPASS) in transition.actions
    assert act.RefuserLavage not in types


@pytest.mark.exigence("EXG-CYC-021")
def test_les_trois_valeurs_de_politique_sont_couvertes():
    assert {p.value for p in PolitiqueDefaillance} == {"BLOCK", "DEGRADED", "BYPASS"}


# Variantes de gardes forçant chaque branche de la matrice.
_VARIANTES = [
    Gardes(horodatage=H, politique=p)
    for p in PolitiqueDefaillance
] + [
    Gardes(
        horodatage=H,
        essais_positionnement=2,
        essais_stabilite=3,
        essais_qualite=2,
        systeme_lavage_pret=False,
        score_recalage_suffisant=False,
        politique=p,
    )
    for p in PolitiqueDefaillance
]


@pytest.mark.exigence("EXG-CYC-030")
def test_tout_passage_en_degrade_est_declare():
    """EXG-CYC-030 — toute transition dont l'état d'arrivée est DEGRADED
    contient l'action DeclarerModeDegrade, quel que soit le chemin."""
    passages_en_degrade = 0
    for (etat, evenement) in sorted(PAIRES_LEGALES_PORTIQUE,
                                    key=lambda p: (p[0].value, p[1].value)):
        for gardes in _VARIANTES:
            try:
                transition = step_portique(etat, evenement, gardes)
            except Exception:
                continue
            if transition.etat_suivant is P.DEGRADED and transition.etat_courant is not P.DEGRADED:
                passages_en_degrade += 1
                assert any(
                    isinstance(a, act.DeclarerModeDegrade) for a in transition.actions
                ), f"passage en DEGRADED non déclaré : {etat} --{evenement}-->"
    # Les deux chemins de la matrice vers DEGRADED existent bien :
    # SELF_TEST/autotest_partiel et BEFORE_PROCESSING/conditions non réunies.
    assert passages_en_degrade >= 2

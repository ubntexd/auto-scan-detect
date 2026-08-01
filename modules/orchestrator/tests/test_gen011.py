"""EXG-GEN-011 — données insuffisantes (score de recalage sous le seuil) :
verdict suspendu, jamais affirmatif."""

from __future__ import annotations

import pytest

from orchestrator import EtatDossier, Evenement, Gardes, step_dossier
from orchestrator import actions as act

D = EtatDossier
E = Evenement
H = "2026-08-01T12:00:00Z"


def _suspendu(transition):
    return next(
        a for a in transition.actions if isinstance(a, act.EmettreVerdictSuspendu)
    )


@pytest.mark.exigence("EXG-GEN-011")
def test_score_recalage_insuffisant_verdict_suspendu():
    transition = step_dossier(
        D.COMPARING,
        E.COMPARAISON_TERMINEE,
        Gardes(horodatage=H, score_recalage_suffisant=False),
    )
    assert transition.etat_suivant is D.REPORT_READY
    types = {type(a) for a in transition.actions}
    # verdict suspendu, dossier « à vérifier »
    assert act.EmettreVerdictSuspendu in types
    suspendu = _suspendu(transition)
    assert suspendu.mention == "A_VERIFIER"
    assert suspendu.motif == "SCORE_RECALAGE_INSUFFISANT"
    # jamais affirmatif
    assert act.EmettreVerdict not in types


@pytest.mark.exigence("EXG-GEN-011")
def test_dossier_incomplet_verdict_suspendu_meme_avec_bon_score():
    """Audit tour 2 : données insuffisantes = dossier marqué incomplet ;
    même avec un score de recalage suffisant, le verdict est SUSPENDU
    (motif DOSSIER_INCOMPLET), jamais affirmatif."""
    transition = step_dossier(
        D.COMPARING,
        E.COMPARAISON_TERMINEE,
        Gardes(horodatage=H, score_recalage_suffisant=True, dossier_complet=False),
    )
    assert transition.etat_suivant is D.REPORT_READY
    types = {type(a) for a in transition.actions}
    assert act.EmettreVerdictSuspendu in types
    assert _suspendu(transition).motif == "DOSSIER_INCOMPLET"
    assert act.EmettreVerdict not in types


@pytest.mark.exigence("EXG-GEN-011")
def test_score_recalage_suffisant_verdict_affirmatif():
    """Contre-épreuve : avec des données suffisantes ET un dossier complet,
    le verdict est émis et n'est pas suspendu."""
    transition = step_dossier(
        D.COMPARING,
        E.COMPARAISON_TERMINEE,
        Gardes(horodatage=H, score_recalage_suffisant=True, dossier_complet=True),
    )
    types = {type(a) for a in transition.actions}
    assert act.EmettreVerdict in types
    assert act.EmettreVerdictSuspendu not in types

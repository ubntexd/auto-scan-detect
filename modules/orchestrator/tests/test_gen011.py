"""EXG-GEN-011 — données insuffisantes (score de recalage sous le seuil) :
verdict suspendu, jamais affirmatif."""

from __future__ import annotations

import pytest

from orchestrator import EtatDossier, Evenement, Gardes, step_dossier
from orchestrator import actions as act

D = EtatDossier
E = Evenement
H = "2026-08-01T12:00:00Z"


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
    assert act.DeclarerVerdictSuspendu in types
    suspendu = next(
        a for a in transition.actions if isinstance(a, act.DeclarerVerdictSuspendu)
    )
    assert suspendu.mention == "A_VERIFIER"
    # jamais affirmatif
    assert act.EmettreVerdict not in types


@pytest.mark.exigence("EXG-GEN-011")
def test_score_recalage_suffisant_verdict_affirmatif():
    """Contre-épreuve : avec des données suffisantes, le verdict est émis et
    n'est pas suspendu."""
    transition = step_dossier(
        D.COMPARING,
        E.COMPARAISON_TERMINEE,
        Gardes(horodatage=H, score_recalage_suffisant=True),
    )
    types = {type(a) for a in transition.actions}
    assert act.EmettreVerdict in types
    assert act.DeclarerVerdictSuspendu not in types

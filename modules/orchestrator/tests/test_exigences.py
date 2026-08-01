"""Couverture des exigences §3."""

import pytest

from orchestrator import (
    AppliquerPolitique,
    DeclarerModeDegrade,
    DossierClosIncomplet,
    DossierMachine,
    EtatDossier,
    EtatPortique,
    Evenement,
    MarquagePositionnementNonConforme,
    NotifierRohanWash,
    PolitiqueDefaillance,
    PortiqueMachine,
    PublierEtat,
    TransitionInterdite,
    Verdict,
    VerdictEtRapport,
    VerdictSuspendu,
)
from helpers import conditions_ok, gardes


def _has(actions, typ) -> bool:
    return any(isinstance(a, typ) for a in actions)


@pytest.mark.exigence("EXG-CYC-001")
def test_exg_cyc_001_anomalie_retournee():
    with pytest.raises(TransitionInterdite) as exc:
        PortiqueMachine.step(EtatPortique.OFFLINE, Evenement.STABLE, gardes())
    a = exc.value.anomalie
    assert a.code == "EXG-CYC-001"
    assert a.etat == "OFFLINE"
    assert a.evenement == "stable"


@pytest.mark.exigence("EXG-CYC-002")
def test_exg_cyc_002_journal_horodatage_appelant():
    ts = "2026-01-15T08:30:00+01:00"
    tr = PortiqueMachine.step(
        EtatPortique.OFFLINE, Evenement.MISE_SOUS_TENSION, gardes(horodatage=ts)
    )
    assert tr.journal.etat is EtatPortique.OFFLINE
    assert tr.journal.evenement is Evenement.MISE_SOUS_TENSION
    assert tr.journal.horodatage == ts


@pytest.mark.exigence("EXG-CYC-003")
def test_exg_cyc_003_publier_etat_sur_changement():
    tr = PortiqueMachine.step(
        EtatPortique.OFFLINE, Evenement.MISE_SOUS_TENSION, gardes()
    )
    pubs = [a for a in tr.actions if isinstance(a, PublierEtat)]
    assert len(pubs) == 1
    assert pubs[0].etat is EtatPortique.STARTING


@pytest.mark.exigence("EXG-CYC-003")
def test_exg_cyc_003_pas_publier_sur_self_loop():
    tr = PortiqueMachine.step(
        EtatPortique.STABILITY_CHECK,
        Evenement.INSTABLE,
        gardes(essais_stabilite=1),
    )
    assert tr.etat_suivant is EtatPortique.STABILITY_CHECK
    assert not _has(tr.actions, PublierEtat)


@pytest.mark.exigence("EXG-CYC-020")
@pytest.mark.parametrize(
    "champ",
    [
        "vehicule_identifie",
        "scan_avant_exploitable",
        "calibration_valide",
        "aucune_anomalie_critique",
        "score_qualite_ok",
        "categorie_vehicule_autorisee",
    ],
)
def test_exg_cyc_020_chaque_condition_individuellement(champ):
    """Les 6 conditions EXG-CYC-020 testées une à une."""
    ok = PortiqueMachine.step(
        EtatPortique.BEFORE_PROCESSING,
        Evenement.ANALYSE_TERMINEE,
        gardes(conditions_lavage=conditions_ok()),
    )
    assert ok.etat_suivant is EtatPortique.WASH_AUTHORIZED

    ko = PortiqueMachine.step(
        EtatPortique.BEFORE_PROCESSING,
        Evenement.ANALYSE_TERMINEE,
        gardes(conditions_lavage=conditions_ok(**{champ: False})),
    )
    assert ko.etat_suivant is EtatPortique.DEGRADED
    assert _has(ko.actions, DeclarerModeDegrade)


@pytest.mark.exigence("EXG-CYC-021")
@pytest.mark.parametrize(
    "politique",
    [PolitiqueDefaillance.BLOCK, PolitiqueDefaillance.DEGRADED, PolitiqueDefaillance.BYPASS],
)
def test_exg_cyc_021_politique_defaillance(politique):
    tr = PortiqueMachine.step(
        EtatPortique.BEFORE_PROCESSING,
        Evenement.ANALYSE_TERMINEE,
        gardes(
            conditions_lavage=conditions_ok(score_qualite_ok=False),
            politique=politique,
        ),
    )
    assert tr.etat_suivant is EtatPortique.DEGRADED
    pols = [a for a in tr.actions if isinstance(a, AppliquerPolitique)]
    assert len(pols) == 1
    assert pols[0].politique is politique
    if politique is PolitiqueDefaillance.BYPASS:
        assert _has(tr.actions, NotifierRohanWash)
    else:
        assert not _has(tr.actions, NotifierRohanWash)


@pytest.mark.exigence("EXG-CYC-030")
def test_exg_cyc_030_declaration_mode_degrade():
    tr = PortiqueMachine.step(
        EtatPortique.SELF_TEST,
        Evenement.AUTOTEST_PARTIEL,
        gardes(sous_systeme_non_critique_ko=True),
    )
    assert tr.etat_suivant is EtatPortique.DEGRADED
    assert _has(tr.actions, DeclarerModeDegrade)


@pytest.mark.exigence("EXG-CYC-031")
def test_exg_cyc_031_pas_report_ready_si_pipeline_incomplet():
    tr = DossierMachine.step(
        EtatDossier.COMPARING,
        Evenement.COMPARAISON_TERMINEE,
        gardes(score_recalage=0.9, seuil_recalage=0.5, pipeline_complet=False),
    )
    assert tr.etat_suivant is EtatDossier.CLOS_INCOMPLET
    assert _has(tr.actions, DossierClosIncomplet)
    assert not any(
        isinstance(a, VerdictEtRapport) and a.verdict is Verdict.CONFORME
        for a in tr.actions
    )


@pytest.mark.exigence("EXG-CYC-031")
def test_exg_cyc_031_timeout_clos_incomplet():
    tr = DossierMachine.step(
        EtatDossier.WAITING_AFTER, Evenement.DELAI_DEPASSE, gardes()
    )
    assert tr.etat_suivant is EtatDossier.CLOS_INCOMPLET


@pytest.mark.exigence("EXG-PHY-043")
def test_exg_phy_043_deux_echecs_positionnement():
    tr = PortiqueMachine.step(
        EtatPortique.POSITION_CHECK,
        Evenement.POSE_NON_CONFORME,
        gardes(essais_position=2),
    )
    assert tr.etat_suivant is EtatPortique.SCANNING_SWEEP
    assert _has(tr.actions, MarquagePositionnementNonConforme)


@pytest.mark.exigence("EXG-GEN-011")
def test_exg_gen_011_verdict_suspendu_jamais_affirmatif():
    tr = DossierMachine.step(
        EtatDossier.COMPARING,
        Evenement.COMPARAISON_TERMINEE,
        gardes(score_recalage=0.1, seuil_recalage=0.5),
    )
    assert tr.etat_suivant is EtatDossier.REPORT_READY
    assert _has(tr.actions, VerdictSuspendu)
    for a in tr.actions:
        if isinstance(a, VerdictEtRapport):
            assert a.verdict is not Verdict.CONFORME

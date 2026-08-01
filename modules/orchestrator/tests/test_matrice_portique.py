"""Table de test — transcription intégrale de la matrice §20.2 (oracle §4.1)."""

import pytest

from orchestrator import (
    ArmementTerminaux,
    AutotestComplet,
    ConsigneConducteur,
    ConsigneMoteurCoupe,
    CoupureMaterielle,
    CreerDossier,
    DeclarerModeDegrade,
    DemarrerAfterProcessing,
    DemarrerServices,
    DossierIncomplet,
    EtatPortique,
    Evenement,
    Guidage,
    Incident,
    LancerAutotest,
    Liberation,
    ListeZones,
    MarquagePositionnementNonConforme,
    MesurePose,
    MessageSeparation,
    NotifierRohanWash,
    PasserDossierWaitingAfter,
    PortiqueMachine,
    PublierEtat,
    Reprise,
    TransfertFond,
)
from helpers import conditions_ok, gardes


def _has(actions, typ) -> bool:
    return any(isinstance(a, typ) for a in actions)


@pytest.mark.exigence("EXG-CYC-003")
@pytest.mark.parametrize(
    "state,event,gkwargs,attendu,action_types",
    [
        (EtatPortique.OFFLINE, Evenement.MISE_SOUS_TENSION, {}, EtatPortique.STARTING, (DemarrerServices,)),
        (EtatPortique.STARTING, Evenement.SERVICES_DEMARRES, {}, EtatPortique.SELF_TEST, (LancerAutotest,)),
        (
            EtatPortique.SELF_TEST,
            Evenement.AUTOTEST_OK,
            {"sous_systemes_nominaux": True},
            EtatPortique.READY,
            (),
        ),
        (
            EtatPortique.SELF_TEST,
            Evenement.AUTOTEST_PARTIEL,
            {"sous_systeme_non_critique_ko": True},
            EtatPortique.DEGRADED,
            (DeclarerModeDegrade,),
        ),
        (
            EtatPortique.SELF_TEST,
            Evenement.AUTOTEST_KO,
            {"sous_systeme_critique_ko": True},
            EtatPortique.FAULT,
            (),
        ),
        (
            EtatPortique.READY,
            Evenement.DETECTION_APPROCHE,
            {"aucun_cycle_en_cours": True},
            EtatPortique.VEHICLE_APPROACH,
            (CreerDossier,),
        ),
        (
            EtatPortique.VEHICLE_APPROACH,
            Evenement.VEHICULE_EN_ZONE,
            {"un_seul_vehicule": True},
            EtatPortique.POSITIONING,
            (Guidage,),
        ),
        (
            EtatPortique.VEHICLE_APPROACH,
            Evenement.DEUX_VEHICULES,
            {},
            EtatPortique.REPOSITION,
            (MessageSeparation,),
        ),
        (
            EtatPortique.POSITIONING,
            Evenement.ARRET_DETECTE,
            {},
            EtatPortique.POSITION_CHECK,
            (MesurePose,),
        ),
        (
            EtatPortique.POSITION_CHECK,
            Evenement.POSE_CONFORME,
            {"tolerances_pose_ok": True},
            EtatPortique.STABILITY_CHECK,
            (),
        ),
        (
            EtatPortique.POSITION_CHECK,
            Evenement.POSE_NON_CONFORME,
            {"essais_position": 0},
            EtatPortique.REPOSITION,
            (ConsigneConducteur,),
        ),
        (
            EtatPortique.POSITION_CHECK,
            Evenement.POSE_NON_CONFORME,
            {"essais_position": 2},
            EtatPortique.SCANNING_SWEEP,
            (MarquagePositionnementNonConforme,),
        ),
        (
            EtatPortique.STABILITY_CHECK,
            Evenement.STABLE,
            {"stabilite_exg_phy_044": True},
            EtatPortique.SCANNING_SWEEP,
            (ArmementTerminaux,),
        ),
        (
            EtatPortique.STABILITY_CHECK,
            Evenement.INSTABLE,
            {"essais_stabilite": 1},
            EtatPortique.STABILITY_CHECK,
            (ConsigneMoteurCoupe,),
        ),
        (
            EtatPortique.STABILITY_CHECK,
            Evenement.INSTABLE,
            {"essais_stabilite": 3},
            EtatPortique.RETRY,
            (Incident,),
        ),
        (
            EtatPortique.SCANNING_SWEEP,
            Evenement.SEQUENCE_TERMINEE,
            {},
            EtatPortique.SWEEP_PROCESSING,
            (TransfertFond,),
        ),
        (
            EtatPortique.SWEEP_PROCESSING,
            Evenement.QUALITE_CONFORME,
            {"qualite_exg_qlt_ok": True},
            EtatPortique.SCANNING_TARGET,
            (ListeZones,),
        ),
        (
            EtatPortique.SWEEP_PROCESSING,
            Evenement.QUALITE_INSUFFISANTE,
            {"essais_qualite": 0},
            EtatPortique.RETRY,
            (Reprise,),
        ),
        (
            EtatPortique.SWEEP_PROCESSING,
            Evenement.QUALITE_INSUFFISANTE,
            {"essais_qualite": 2},
            EtatPortique.SCAN_COMPLETE,
            (DossierIncomplet,),
        ),
        (
            EtatPortique.SCANNING_TARGET,
            Evenement.SEQUENCE_TERMINEE,
            {},
            EtatPortique.SCAN_COMPLETE,
            (),
        ),
        (
            EtatPortique.SCANNING_TARGET,
            Evenement.AUCUNE_ZONE,
            {"liste_zones_vide": True},
            EtatPortique.SCAN_COMPLETE,
            (),
        ),
        (
            EtatPortique.SCAN_COMPLETE,
            Evenement.SCAN_AVANT,
            {},
            EtatPortique.BEFORE_PROCESSING,
            (),
        ),
        (
            EtatPortique.SCAN_COMPLETE,
            Evenement.SCAN_APRES,
            {},
            EtatPortique.SCAN_COMPLETE,
            (DemarrerAfterProcessing,),
        ),
        (
            EtatPortique.BEFORE_PROCESSING,
            Evenement.ANALYSE_TERMINEE,
            {"conditions_lavage": conditions_ok()},
            EtatPortique.WASH_AUTHORIZED,
            (NotifierRohanWash,),
        ),
        (
            EtatPortique.BEFORE_PROCESSING,
            Evenement.ANALYSE_TERMINEE,
            {"conditions_lavage": conditions_ok(vehicule_identifie=False)},
            EtatPortique.DEGRADED,
            (DeclarerModeDegrade,),
        ),
        (
            EtatPortique.WASH_AUTHORIZED,
            Evenement.VEHICULE_SORTI,
            {},
            EtatPortique.READY,
            (Liberation, PasserDossierWaitingAfter),
        ),
        (
            EtatPortique.EMERGENCY_STOP,
            Evenement.REARMEMENT_MANUEL,
            {"acquittement_operateur": True},
            EtatPortique.SELF_TEST,
            (AutotestComplet,),
        ),
    ],
)
def test_matrice_transition_legale(state, event, gkwargs, attendu, action_types):
    tr = PortiqueMachine.step(state, event, gardes(**gkwargs))
    assert tr.etat_suivant is attendu
    for typ in action_types:
        assert _has(tr.actions, typ), f"manque {typ.__name__}"
    if attendu is not state:
        assert _has(tr.actions, PublierEtat)


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize("state", list(EtatPortique))
def test_arret_urgence_depuis_tout_etat(state):
    tr = PortiqueMachine.step(state, Evenement.ARRET_URGENCE, gardes())
    assert tr.etat_suivant is EtatPortique.EMERGENCY_STOP
    assert _has(tr.actions, CoupureMaterielle)
    assert _has(tr.actions, PublierEtat)


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize("state", list(EtatPortique))
def test_maintenance_sans_cycle(state):
    tr = PortiqueMachine.step(
        state, Evenement.DEMANDE_MAINTENANCE, gardes(aucun_cycle_en_cours=True)
    )
    assert tr.etat_suivant is EtatPortique.MAINTENANCE

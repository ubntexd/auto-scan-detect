"""Couverture 100 % des transitions légales de la table interne."""

import pytest

from orchestrator.portique import _TABLE as PORTIQUE_TABLE
from orchestrator.dossier import _TABLE as DOSSIER_TABLE
from orchestrator import (
    EtatDossier,
    EtatPortique,
    Evenement,
    DossierMachine,
    PortiqueMachine,
)
from helpers import conditions_ok, gardes


@pytest.mark.exigence("EXG-CYC-001")
def test_couverture_handlers_portique():
    """Chaque entrée de _TABLE portique est exercée au moins une fois."""
    exercised = set()
    samples = [
        (EtatPortique.OFFLINE, Evenement.MISE_SOUS_TENSION, gardes()),
        (EtatPortique.STARTING, Evenement.SERVICES_DEMARRES, gardes()),
        (EtatPortique.SELF_TEST, Evenement.AUTOTEST_OK, gardes(sous_systemes_nominaux=True)),
        (
            EtatPortique.SELF_TEST,
            Evenement.AUTOTEST_PARTIEL,
            gardes(sous_systeme_non_critique_ko=True),
        ),
        (EtatPortique.SELF_TEST, Evenement.AUTOTEST_KO, gardes(sous_systeme_critique_ko=True)),
        (EtatPortique.READY, Evenement.DETECTION_APPROCHE, gardes(aucun_cycle_en_cours=True)),
        (
            EtatPortique.VEHICLE_APPROACH,
            Evenement.VEHICULE_EN_ZONE,
            gardes(un_seul_vehicule=True),
        ),
        (EtatPortique.VEHICLE_APPROACH, Evenement.DEUX_VEHICULES, gardes()),
        (EtatPortique.POSITIONING, Evenement.ARRET_DETECTE, gardes()),
        (
            EtatPortique.POSITION_CHECK,
            Evenement.POSE_CONFORME,
            gardes(tolerances_pose_ok=True),
        ),
        (EtatPortique.POSITION_CHECK, Evenement.POSE_NON_CONFORME, gardes(essais_position=0)),
        (EtatPortique.POSITION_CHECK, Evenement.POSE_NON_CONFORME, gardes(essais_position=2)),
        (
            EtatPortique.STABILITY_CHECK,
            Evenement.STABLE,
            gardes(stabilite_exg_phy_044=True),
        ),
        (EtatPortique.STABILITY_CHECK, Evenement.INSTABLE, gardes(essais_stabilite=0)),
        (EtatPortique.STABILITY_CHECK, Evenement.INSTABLE, gardes(essais_stabilite=3)),
        (EtatPortique.SCANNING_SWEEP, Evenement.SEQUENCE_TERMINEE, gardes()),
        (
            EtatPortique.SWEEP_PROCESSING,
            Evenement.QUALITE_CONFORME,
            gardes(qualite_exg_qlt_ok=True),
        ),
        (
            EtatPortique.SWEEP_PROCESSING,
            Evenement.QUALITE_INSUFFISANTE,
            gardes(essais_qualite=0),
        ),
        (
            EtatPortique.SWEEP_PROCESSING,
            Evenement.QUALITE_INSUFFISANTE,
            gardes(essais_qualite=2),
        ),
        (EtatPortique.SCANNING_TARGET, Evenement.SEQUENCE_TERMINEE, gardes()),
        (
            EtatPortique.SCANNING_TARGET,
            Evenement.AUCUNE_ZONE,
            gardes(liste_zones_vide=True),
        ),
        (EtatPortique.SCAN_COMPLETE, Evenement.SCAN_AVANT, gardes()),
        (EtatPortique.SCAN_COMPLETE, Evenement.SCAN_APRES, gardes()),
        (
            EtatPortique.BEFORE_PROCESSING,
            Evenement.ANALYSE_TERMINEE,
            gardes(conditions_lavage=conditions_ok()),
        ),
        (
            EtatPortique.BEFORE_PROCESSING,
            Evenement.ANALYSE_TERMINEE,
            gardes(conditions_lavage=conditions_ok(vehicule_identifie=False)),
        ),
        (EtatPortique.WASH_AUTHORIZED, Evenement.VEHICULE_SORTI, gardes()),
        (
            EtatPortique.EMERGENCY_STOP,
            Evenement.REARMEMENT_MANUEL,
            gardes(acquittement_operateur=True),
        ),
    ]
    for state, event, g in samples:
        PortiqueMachine.step(state, event, g)
        exercised.add((state, event))

    assert set(PORTIQUE_TABLE.keys()) <= exercised


@pytest.mark.exigence("EXG-CYC-004")
def test_couverture_handlers_dossier():
    samples = [
        (EtatDossier.OUVERT, Evenement.DEMARRER_AVANT, gardes()),
        (EtatDossier.AVANT_EN_COURS, Evenement.LIBERATION_LAVAGE, gardes()),
        (
            EtatDossier.WAITING_AFTER,
            Evenement.RETOUR_IDENTIFIE,
            gardes(dossier_avant_trouve=True),
        ),
        (EtatDossier.WAITING_AFTER, Evenement.DELAI_DEPASSE, gardes()),
        (EtatDossier.WAITING_AFTER, Evenement.SCAN_APRES, gardes()),
        (EtatDossier.AFTER_PROCESSING, Evenement.ANALYSE_TERMINEE, gardes()),
        (
            EtatDossier.COMPARING,
            Evenement.COMPARAISON_TERMINEE,
            gardes(score_recalage=0.9, seuil_recalage=0.5),
        ),
        (
            EtatDossier.COMPARING,
            Evenement.COMPARAISON_TERMINEE,
            gardes(score_recalage=0.1, seuil_recalage=0.5),
        ),
    ]
    exercised = set()
    for state, event, g in samples:
        DossierMachine.step(state, event, g)
        exercised.add((state, event))
    assert set(DOSSIER_TABLE.keys()) <= exercised

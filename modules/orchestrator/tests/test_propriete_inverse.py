"""Propriété inverse — produit cartésien états × événements hors matrice (oracle §4.2)."""

import pytest

from orchestrator import (
    EtatDossier,
    EtatPortique,
    Evenement,
    DossierMachine,
    PortiqueMachine,
    TransitionInterdite,
)
from helpers import gardes

# Couples (état, événement) légaux pour le portique (hors globaux urgence/maintenance)
_LEGAUX_PORTIQUE: set[tuple[EtatPortique, Evenement]] = {
    (EtatPortique.OFFLINE, Evenement.MISE_SOUS_TENSION),
    (EtatPortique.STARTING, Evenement.SERVICES_DEMARRES),
    (EtatPortique.SELF_TEST, Evenement.AUTOTEST_OK),
    (EtatPortique.SELF_TEST, Evenement.AUTOTEST_PARTIEL),
    (EtatPortique.SELF_TEST, Evenement.AUTOTEST_KO),
    (EtatPortique.READY, Evenement.DETECTION_APPROCHE),
    (EtatPortique.VEHICLE_APPROACH, Evenement.VEHICULE_EN_ZONE),
    (EtatPortique.VEHICLE_APPROACH, Evenement.DEUX_VEHICULES),
    (EtatPortique.POSITIONING, Evenement.ARRET_DETECTE),
    (EtatPortique.POSITION_CHECK, Evenement.POSE_CONFORME),
    (EtatPortique.POSITION_CHECK, Evenement.POSE_NON_CONFORME),
    (EtatPortique.STABILITY_CHECK, Evenement.STABLE),
    (EtatPortique.STABILITY_CHECK, Evenement.INSTABLE),
    (EtatPortique.SCANNING_SWEEP, Evenement.SEQUENCE_TERMINEE),
    (EtatPortique.SWEEP_PROCESSING, Evenement.QUALITE_CONFORME),
    (EtatPortique.SWEEP_PROCESSING, Evenement.QUALITE_INSUFFISANTE),
    (EtatPortique.SCANNING_TARGET, Evenement.SEQUENCE_TERMINEE),
    (EtatPortique.SCANNING_TARGET, Evenement.AUCUNE_ZONE),
    (EtatPortique.SCAN_COMPLETE, Evenement.SCAN_AVANT),
    (EtatPortique.SCAN_COMPLETE, Evenement.SCAN_APRES),
    (EtatPortique.BEFORE_PROCESSING, Evenement.ANALYSE_TERMINEE),
    (EtatPortique.WASH_AUTHORIZED, Evenement.VEHICULE_SORTI),
    (EtatPortique.EMERGENCY_STOP, Evenement.REARMEMENT_MANUEL),
}

_GLOBAUX = {Evenement.ARRET_URGENCE, Evenement.DEMANDE_MAINTENANCE}

_LEGAUX_DOSSIER: set[tuple[EtatDossier, Evenement]] = {
    (EtatDossier.OUVERT, Evenement.DEMARRER_AVANT),
    (EtatDossier.AVANT_EN_COURS, Evenement.LIBERATION_LAVAGE),
    (EtatDossier.WAITING_AFTER, Evenement.RETOUR_IDENTIFIE),
    (EtatDossier.WAITING_AFTER, Evenement.DELAI_DEPASSE),
    (EtatDossier.WAITING_AFTER, Evenement.SCAN_APRES),
    (EtatDossier.AFTER_PROCESSING, Evenement.ANALYSE_TERMINEE),
    (EtatDossier.COMPARING, Evenement.COMPARAISON_TERMINEE),
}


def _couples_interdits_portique():
    for state in EtatPortique:
        for event in Evenement:
            if event in _GLOBAUX:
                continue
            if (state, event) in _LEGAUX_PORTIQUE:
                continue
            yield state, event


def _couples_interdits_dossier():
    for state in EtatDossier:
        for event in Evenement:
            if (state, event) in _LEGAUX_DOSSIER:
                continue
            yield state, event


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize("state,event", list(_couples_interdits_portique()))
def test_transition_interdite_portique(state, event):
    with pytest.raises(TransitionInterdite) as exc:
        PortiqueMachine.step(state, event, gardes())
    assert exc.value.anomalie.code == "EXG-CYC-001"
    assert exc.value.anomalie.etat == state.value
    assert exc.value.anomalie.evenement == event.value


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize("state,event", list(_couples_interdits_dossier()))
def test_transition_interdite_dossier(state, event):
    with pytest.raises(TransitionInterdite) as exc:
        DossierMachine.step(state, event, gardes())
    assert exc.value.anomalie.code == "EXG-CYC-001"


@pytest.mark.exigence("EXG-CYC-001")
def test_garde_echouee_sur_transition_connue():
    """Handlers présents mais aucune garde vraie → TransitionInterdite."""
    with pytest.raises(TransitionInterdite):
        PortiqueMachine.step(
            EtatPortique.POSITION_CHECK,
            Evenement.POSE_CONFORME,
            gardes(tolerances_pose_ok=False),
        )
    with pytest.raises(TransitionInterdite):
        PortiqueMachine.step(
            EtatPortique.BEFORE_PROCESSING,
            Evenement.ANALYSE_TERMINEE,
            gardes(conditions_lavage=None),
        )
    with pytest.raises(TransitionInterdite):
        DossierMachine.step(
            EtatDossier.WAITING_AFTER,
            Evenement.RETOUR_IDENTIFIE,
            gardes(dossier_avant_trouve=False),
        )


@pytest.mark.exigence("EXG-CYC-001")
def test_maintenance_refusee_si_cycle_actif():
    with pytest.raises(TransitionInterdite) as exc:
        PortiqueMachine.step(
            EtatPortique.SCANNING_SWEEP,
            Evenement.DEMANDE_MAINTENANCE,
            gardes(aucun_cycle_en_cours=False),
        )
    assert exc.value.anomalie is not None

"""Table de test = matrice §20.2 intégrale (une entrée par ligne de la
matrice), plus l'enregistrement journalisable (EXG-CYC-002) et la
publication d'état (EXG-CYC-003)."""

from __future__ import annotations

import pytest

from orchestrator import (
    EtatDossier,
    EtatPortique,
    Evenement,
    Gardes,
    step_dossier,
    step_portique,
)
from orchestrator import actions as act

H = "2026-08-01T12:00:00Z"

P = EtatPortique
D = EtatDossier
E = Evenement

# (id_ligne, automate, etat, evenement, kwargs gardes, etat_suivant,
#  types d'actions attendus hors PublierEtat)
TABLE_MATRICE = [
    ("P01_offline_mise_sous_tension", "P", P.OFFLINE, E.MISE_SOUS_TENSION, {},
     P.STARTING, {act.DemarrerServices}),
    ("P02_starting_services_demarres", "P", P.STARTING, E.SERVICES_DEMARRES, {},
     P.SELF_TEST, {act.LancerAutotest}),
    ("P03_selftest_ok", "P", P.SELF_TEST, E.AUTOTEST_OK, {},
     P.READY, set()),
    ("P04_selftest_partiel", "P", P.SELF_TEST, E.AUTOTEST_PARTIEL, {},
     P.DEGRADED, {act.Alerte, act.DeclarerCapaciteReduite, act.DeclarerModeDegrade}),
    ("P05_selftest_ko", "P", P.SELF_TEST, E.AUTOTEST_KO, {},
     P.FAULT, {act.Alerte}),
    ("P06_ready_detection_approche", "P", P.READY, E.DETECTION_APPROCHE,
     {"aucun_cycle_en_cours": True}, P.VEHICLE_APPROACH, {act.CreerDossier}),
    ("P07_approach_vehicule_en_zone", "P", P.VEHICLE_APPROACH, E.VEHICULE_EN_ZONE,
     {"un_seul_vehicule": True}, P.POSITIONING, {act.GuidageConducteur}),
    ("P08_approach_deux_vehicules", "P", P.VEHICLE_APPROACH, E.DEUX_VEHICULES, {},
     P.REPOSITION, {act.MessageSeparation}),
    ("P09_positioning_arret_detecte", "P", P.POSITIONING, E.ARRET_DETECTE, {},
     P.POSITION_CHECK, {act.MesurerPose}),
    ("P10_poscheck_conforme", "P", P.POSITION_CHECK, E.POSE_CONFORME, {},
     P.STABILITY_CHECK, set()),
    ("P11_poscheck_non_conforme_essais_1", "P", P.POSITION_CHECK,
     E.POSE_NON_CONFORME, {"essais_positionnement": 1},
     P.REPOSITION, {act.ConsigneConducteur}),
    ("P12_poscheck_non_conforme_essais_2", "P", P.POSITION_CHECK,
     E.POSE_NON_CONFORME, {"essais_positionnement": 2},
     P.SCANNING_SWEEP, {act.MarquerPositionnementNonConforme}),
    ("P13_stability_stable", "P", P.STABILITY_CHECK, E.STABLE, {},
     P.SCANNING_SWEEP, {act.ArmerTerminaux}),
    ("P14_stability_instable_essais_2", "P", P.STABILITY_CHECK, E.INSTABLE,
     {"essais_stabilite": 2}, P.STABILITY_CHECK, {act.ConsigneConducteur}),
    ("P15_stability_instable_essais_3", "P", P.STABILITY_CHECK, E.INSTABLE,
     {"essais_stabilite": 3}, P.RETRY, {act.DeclarerIncident}),
    ("P16_sweep_sequence_terminee", "P", P.SCANNING_SWEEP, E.SEQUENCE_TERMINEE, {},
     P.SWEEP_PROCESSING, {act.TransfererFond}),
    ("P17_sweepproc_qualite_conforme", "P", P.SWEEP_PROCESSING, E.QUALITE_CONFORME,
     {}, P.SCANNING_TARGET, {act.EtablirListeZones}),
    ("P18_sweepproc_qualite_insuffisante_essais_1", "P", P.SWEEP_PROCESSING,
     E.QUALITE_INSUFFISANTE, {"essais_qualite": 1},
     P.RETRY, {act.ReprendreSequence}),
    ("P19_sweepproc_qualite_insuffisante_essais_2", "P", P.SWEEP_PROCESSING,
     E.QUALITE_INSUFFISANTE, {"essais_qualite": 2},
     P.SCAN_COMPLETE, {act.MarquerDossierIncomplet}),
    ("P20_target_sequence_terminee", "P", P.SCANNING_TARGET, E.SEQUENCE_TERMINEE,
     {}, P.SCAN_COMPLETE, set()),
    ("P21_target_aucune_zone", "P", P.SCANNING_TARGET, E.AUCUNE_ZONE, {},
     P.SCAN_COMPLETE, set()),
    ("P22_complete_scan_avant", "P", P.SCAN_COMPLETE, E.SCAN_AVANT, {},
     P.BEFORE_PROCESSING, {act.LancerAnalyseIA}),
    ("P23_complete_scan_apres", "P", P.SCAN_COMPLETE, E.SCAN_APRES, {},
     P.READY, {act.LancerAnalyseIA, act.LibererPortique}),
    ("P24_before_conditions_reunies", "P", P.BEFORE_PROCESSING, E.ANALYSE_TERMINEE,
     {}, P.WASH_AUTHORIZED, {act.NotifierRohanWash}),
    ("P25_before_conditions_non_reunies", "P", P.BEFORE_PROCESSING,
     E.ANALYSE_TERMINEE, {"systeme_lavage_pret": False},
     P.DEGRADED,
     {act.DeclarerModeDegrade, act.AppliquerPolitique, act.RefuserLavage}),
    ("P26_wash_vehicule_sorti", "P", P.WASH_AUTHORIZED, E.VEHICULE_SORTI, {},
     P.READY, {act.LibererPortique}),
    ("P27_ready_retour_identifie", "P", P.READY, E.RETOUR_IDENTIFIE,
     {"dossier_avant_trouve": True}, P.POSITIONING,
     {act.ReprendreScanApres, act.GuidageConducteur}),
    ("P28_emergency_rearmement", "P", P.EMERGENCY_STOP, E.REARMEMENT_MANUEL,
     {"acquittement_operateur": True}, P.SELF_TEST, {act.LancerAutotestComplet}),
    # Amendement SA-1 (audit tour 2) : sortie de l'impasse DEGRADED
    ("P29_degraded_vehicule_sorti_SA1", "P", P.DEGRADED, E.VEHICULE_SORTI, {},
     P.READY, {act.LibererPortique}),
    # --- automate dossier ---
    ("D01_ouvert_scan_avant", "D", D.OUVERT, E.SCAN_AVANT, {},
     D.AVANT_EN_COURS, {act.LancerAnalyseIA}),
    ("D02_avant_vehicule_sorti", "D", D.AVANT_EN_COURS, E.VEHICULE_SORTI, {},
     D.WAITING_AFTER, {act.LibererPortique}),
    ("D03_waiting_scan_apres", "D", D.WAITING_AFTER, E.SCAN_APRES, {},
     D.AFTER_PROCESSING, {act.LancerAnalyseIA}),
    ("D04_waiting_delai_depasse", "D", D.WAITING_AFTER, E.DELAI_DEPASSE,
     {"delai_apres_timeout_depasse": True}, D.CLOS_INCOMPLET,
     {act.CloreDossierIncomplet, act.MarquerDossierIncomplet}),
    ("D05_after_analyse_terminee", "D", D.AFTER_PROCESSING, E.ANALYSE_TERMINEE, {},
     D.COMPARING, {act.Recaler}),
    ("D06_comparing_score_ok", "D", D.COMPARING, E.COMPARAISON_TERMINEE,
     {"score_recalage_suffisant": True, "dossier_complet": True}, D.REPORT_READY,
     {act.EmettreVerdict, act.GenererRapport}),
    ("D07_comparing_score_insuffisant", "D", D.COMPARING, E.COMPARAISON_TERMINEE,
     {"score_recalage_suffisant": False}, D.REPORT_READY,
     {act.EmettreVerdictSuspendu, act.GenererRapport}),
    # Audit tour 2 : dossier marqué incomplet -> verdict suspendu même si le
    # score de recalage est bon
    ("D08_comparing_dossier_incomplet", "D", D.COMPARING, E.COMPARAISON_TERMINEE,
     {"score_recalage_suffisant": True, "dossier_complet": False}, D.REPORT_READY,
     {act.EmettreVerdictSuspendu, act.GenererRapport}),
]

IDS = [ligne[0] for ligne in TABLE_MATRICE]


def _executer(automate, etat, evenement, kwargs):
    gardes = Gardes(horodatage=H, **kwargs)
    step = step_portique if automate == "P" else step_dossier
    return step(etat, evenement, gardes)


@pytest.mark.exigence("EXG-CYC-002")
@pytest.mark.parametrize(
    "ligne_id,automate,etat,evenement,kwargs,attendu,types_actions",
    TABLE_MATRICE,
    ids=IDS,
)
def test_ligne_matrice(ligne_id, automate, etat, evenement, kwargs, attendu,
                       types_actions):
    """Chaque ligne de la matrice §20.2 : état suivant + actions + un
    enregistrement journalisable portant (état, événement, horodatage de
    l'appelant)."""
    transition = _executer(automate, etat, evenement, kwargs)
    assert transition.etat_suivant is attendu
    obtenues = {type(a) for a in transition.actions} - {act.PublierEtat}
    assert obtenues == types_actions
    # EXG-CYC-002 — enregistrement journalisable
    assert transition.etat_courant is etat
    assert transition.evenement is evenement
    assert transition.horodatage == H
    enregistrement = transition.enregistrement
    assert enregistrement["etat_courant"] == etat.value
    assert enregistrement["evenement"] == evenement.value
    assert enregistrement["etat_suivant"] == attendu.value
    assert enregistrement["horodatage"] == H


@pytest.mark.exigence("EXG-CYC-003")
@pytest.mark.parametrize(
    "ligne_id,automate,etat,evenement,kwargs,attendu,types_actions",
    TABLE_MATRICE,
    ids=IDS,
)
def test_publication_etat(ligne_id, automate, etat, evenement, kwargs, attendu,
                          types_actions):
    """EXG-CYC-003 — l'action PublierEtat(état suivant) est émise à chaque
    changement d'état (et uniquement à un changement)."""
    transition = _executer(automate, etat, evenement, kwargs)
    publications = [a for a in transition.actions if isinstance(a, act.PublierEtat)]
    if attendu is not etat:
        assert publications == [act.PublierEtat(attendu.value)]
    else:
        assert publications == []


@pytest.mark.exigence("EXG-CYC-003")
def test_publication_absente_sur_auto_transition():
    """Auto-transition (STABILITY_CHECK instable, essais < 3) : pas de
    changement d'état, donc pas de PublierEtat."""
    transition = step_portique(
        P.STABILITY_CHECK, E.INSTABLE, Gardes(horodatage=H, essais_stabilite=0)
    )
    assert transition.etat_suivant is P.STABILITY_CHECK
    assert not any(isinstance(a, act.PublierEtat) for a in transition.actions)


@pytest.mark.exigence("EXG-CYC-002")
@pytest.mark.parametrize("etat", list(EtatPortique), ids=[e.value for e in EtatPortique])
def test_arret_urgence_depuis_tout_etat(etat):
    """« tout état | arret_urgence | — | EMERGENCY_STOP | coupure matérielle »."""
    transition = step_portique(etat, E.ARRET_URGENCE, Gardes(horodatage=H))
    assert transition.etat_suivant is P.EMERGENCY_STOP
    assert act.CouperMateriel() in transition.actions


ETATS_AVEC_MAINTENANCE = [
    e for e in EtatPortique if e not in (P.EMERGENCY_STOP, P.OFFLINE)
]


@pytest.mark.exigence("EXG-CYC-002")
@pytest.mark.parametrize(
    "etat", ETATS_AVEC_MAINTENANCE, ids=[e.value for e in ETATS_AVEC_MAINTENANCE]
)
def test_maintenance_depuis_tout_etat_sans_cycle_actif(etat):
    """« tout état | demande_maintenance | aucun cycle actif | MAINTENANCE » —
    Q5 DÉCIDÉ (audit tour 2) : sauf EMERGENCY_STOP et OFFLINE."""
    transition = step_portique(
        etat, E.DEMANDE_MAINTENANCE, Gardes(horodatage=H, aucun_cycle_actif=True)
    )
    assert transition.etat_suivant is P.MAINTENANCE


@pytest.mark.exigence("EXG-PHY-043")
def test_exg_phy_043_deux_echecs_positionnement_poursuite_marquee():
    """EXG-PHY-043 — après 2 échecs de positionnement, le cycle se poursuit
    (SCANNING_SWEEP) avec marquage « positionnement non conforme »."""
    transition = step_portique(
        P.POSITION_CHECK,
        E.POSE_NON_CONFORME,
        Gardes(horodatage=H, essais_positionnement=2),
    )
    assert transition.etat_suivant is P.SCANNING_SWEEP
    assert act.MarquerPositionnementNonConforme() in transition.actions
    # et en dessous de 2 essais, on redemande un positionnement
    reposition = step_portique(
        P.POSITION_CHECK,
        E.POSE_NON_CONFORME,
        Gardes(horodatage=H, essais_positionnement=1),
    )
    assert reposition.etat_suivant is P.REPOSITION
    assert act.MarquerPositionnementNonConforme() not in reposition.actions

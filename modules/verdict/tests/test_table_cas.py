"""Oracle §4.1 — table de cas (≥ 40) couvrant chaque règle ET chaque paire
de priorités adjacentes de la MISSION §2."""

import pytest

from verdict import (
    ClasseAnomalie,
    EtatFace,
    FaceVehicule,
    PolitiqueDefaillance,
    StatutAnomalie,
    Verdict,
    produire_verdict,
)
from conftest import ano, entree, faces_ok

F = FaceVehicule
S = StatutAnomalie
V = Verdict
P = PolitiqueDefaillance

NC = EtatFace(score_recalage_ok=True, comparable=False)  # face non comparable
RECALAGE_KO = EtatFace(score_recalage_ok=False, comparable=True)  # Q2

# (id, surcharges de l'entrée, verdict attendu, secondaires attendus,
#  certifie attendu, revue_humaine attendue)
CAS = [
    # ---- Règle 1 : ANALYSE_IMPOSSIBLE (jamais certifié — tour 2) ----------
    ("C01_donnees_insuffisantes", dict(donnees_suffisantes=False), V.ANALYSE_IMPOSSIBLE, (), False, False),
    ("C02_pipeline_incomplet_faces_vides", dict(faces={}), V.ANALYSE_IMPOSSIBLE, (), False, False),
    ("C03_donnees_ko_et_faces_vides", dict(donnees_suffisantes=False, faces={}), V.ANALYSE_IMPOSSIBLE, (), False, False),
    ("C04_donnees_ko_politique_degraded", dict(donnees_suffisantes=False, politique=P.DEGRADED), V.ANALYSE_IMPOSSIBLE, (), False, False),
    # ---- Paire 1/2 : la règle 1 prime sur la règle 2 ----------------------
    ("C05_r1_prime_sur_r2_dossier", dict(donnees_suffisantes=False, dossier_complet=False), V.ANALYSE_IMPOSSIBLE, (V.DOSSIER_INCOMPLET,), False, False),
    ("C06_r1_prime_sur_r2_vues", dict(donnees_suffisantes=False, vues_obligatoires_valides=False), V.ANALYSE_IMPOSSIBLE, (V.DOSSIER_INCOMPLET,), False, False),
    # ---- Règle 2 : DOSSIER_INCOMPLET (jamais certifié — tour 2) -----------
    ("C07_dossier_incomplet", dict(dossier_complet=False), V.DOSSIER_INCOMPLET, (), False, False),
    ("C08_vues_invalides", dict(vues_obligatoires_valides=False), V.DOSSIER_INCOMPLET, (), False, False),
    ("C09_dossier_et_vues_ko", dict(dossier_complet=False, vues_obligatoires_valides=False), V.DOSSIER_INCOMPLET, (), False, False),
    # ---- Paire 2/3 : la règle 2 prime sur la règle 3 ----------------------
    ("C10_r2_prime_sur_r3_to_review", dict(dossier_complet=False, anomalies=(ano(S.TO_REVIEW),)), V.DOSSIER_INCOMPLET, (V.A_VERIFIER,), False, False),
    ("C11_r2_prime_sur_r3_face_nc", dict(vues_obligatoires_valides=False, faces={**faces_ok(), F.AVANT: NC}), V.DOSSIER_INCOMPLET, (V.A_VERIFIER,), False, False),
    # ---- Règle 3 : A_VERIFIER ---------------------------------------------
    ("C12_to_review", dict(anomalies=(ano(S.TO_REVIEW),)), V.A_VERIFIER, (), True, True),
    ("C13_low_confidence", dict(anomalies=(ano(S.LOW_CONFIDENCE, confiance=0.3),)), V.A_VERIFIER, (), True, True),
    ("C14_face_non_comparable", dict(faces={**faces_ok(), F.FLANC_GAUCHE: NC}), V.A_VERIFIER, (), True, True),
    ("C15_recalage_sous_seuil", dict(faces={**faces_ok(), F.ARRIERE: RECALAGE_KO}), V.A_VERIFIER, (), True, True),
    ("C16_to_review_et_face_nc", dict(anomalies=(ano(S.TO_REVIEW),), faces={**faces_ok(), F.AVANT: NC}), V.A_VERIFIER, (), True, True),
    # ---- Paire 3/4 : la règle 3 prime sur la règle 4 ----------------------
    ("C17_r3_prime_sur_r4_to_review", dict(anomalies=(ano(S.TO_REVIEW), ano(S.POSSIBLE_NEW_DAMAGE))), V.A_VERIFIER, (V.DIFFERENCE_APRES_LAVAGE,), True, True),
    ("C18_r3_prime_sur_r4_face_nc", dict(faces={**faces_ok(), F.SURFACES_HAUTES: NC}, anomalies=(ano(S.POSSIBLE_NEW_DAMAGE),)), V.A_VERIFIER, (V.DIFFERENCE_APRES_LAVAGE,), True, True),
    # ---- Règle 4 : DIFFERENCE_APRES_LAVAGE --------------------------------
    ("C19_possible_new_damage", dict(anomalies=(ano(S.POSSIBLE_NEW_DAMAGE),)), V.DIFFERENCE_APRES_LAVAGE, (), True, True),
    ("C20_deux_possible_new_damage", dict(anomalies=(ano(S.POSSIBLE_NEW_DAMAGE), ano(S.POSSIBLE_NEW_DAMAGE, classe=ClasseAnomalie.BOSSE, face=F.ARRIERE))), V.DIFFERENCE_APRES_LAVAGE, (), True, True),
    ("C21_pnd_politique_degraded", dict(anomalies=(ano(S.POSSIBLE_NEW_DAMAGE),), politique=P.DEGRADED), V.DIFFERENCE_APRES_LAVAGE, (), False, True),
    # ---- Paire 4/5 : la règle 4 prime sur la règle 5 ----------------------
    ("C22_r4_prime_sur_r5", dict(anomalies=(ano(S.POSSIBLE_NEW_DAMAGE), ano(S.PERSISTENT_DIRT, classe=ClasseAnomalie.SALISSURE_LOCALISEE))), V.DIFFERENCE_APRES_LAVAGE, (V.NOUVEAU_LAVAGE_RECOMMANDE,), True, True),
    # ---- Règle 5 : NOUVEAU_LAVAGE_RECOMMANDE ------------------------------
    ("C23_persistent_dirt", dict(anomalies=(ano(S.PERSISTENT_DIRT, classe=ClasseAnomalie.SALISSURE_LOCALISEE),)), V.NOUVEAU_LAVAGE_RECOMMANDE, (), True, False),
    ("C24_persistent_dirt_etendue", dict(anomalies=(ano(S.PERSISTENT_DIRT, classe=ClasseAnomalie.SALISSURE_ETENDUE, face=F.SURFACES_HAUTES),)), V.NOUVEAU_LAVAGE_RECOMMANDE, (), True, False),
    # ---- Paire 5/6 : la règle 5 prime sur la règle 6 ----------------------
    ("C25_r5_prime_sur_r6", dict(anomalies=(ano(S.PERSISTENT_DIRT, classe=ClasseAnomalie.TACHE), ano(S.PRE_EXISTING))), V.NOUVEAU_LAVAGE_RECOMMANDE, (V.DEFAUT_PREEXISTANT,), True, False),
    # ---- Règle 6 : DEFAUT_PREEXISTANT -------------------------------------
    ("C26_pre_existing", dict(anomalies=(ano(S.PRE_EXISTING),)), V.DEFAUT_PREEXISTANT, (), True, False),
    ("C27_plusieurs_pre_existing", dict(anomalies=(ano(S.PRE_EXISTING), ano(S.PRE_EXISTING, classe=ClasseAnomalie.ERAFLURE, face=F.FLANC_DROIT))), V.DEFAUT_PREEXISTANT, (), True, False),
    # ---- Paire 6/7 : la règle 6 prime sur CONFORME ------------------------
    ("C28_r6_prime_sur_r7", dict(anomalies=(ano(S.PRE_EXISTING), ano(S.REJECTED, classe=ClasseAnomalie.REFLET))), V.DEFAUT_PREEXISTANT, (), True, False),
    ("C29_rejected_seul_conforme", dict(anomalies=(ano(S.REJECTED, classe=ClasseAnomalie.REFLET),)), V.CONFORME, (), True, False),
    # ---- Règle 7 : CONFORME ------------------------------------------------
    ("C30_nominal_conforme", dict(), V.CONFORME, (), True, False),
    ("C31_closed_conforme", dict(anomalies=(ano(S.CLOSED),)), V.CONFORME, (), True, False),
    # Arbitrage tour 2 (Q3 DÉCIDÉ) : DETECTED/CONFIRMED = triage incomplet → A_VERIFIER
    ("C32_detected_triage_incomplet", dict(anomalies=(ano(S.DETECTED),)), V.A_VERIFIER, (), True, True),
    ("C33_confirmed_triage_incomplet", dict(anomalies=(ano(S.CONFIRMED),)), V.A_VERIFIER, (), True, True),
    ("C34_non_exploitable_neutre", dict(anomalies=(ano(S.NON_EXPLOITABLE, classe=ClasseAnomalie.ZONE_NON_EXPLOITABLE),)), V.CONFORME, (), True, False),  # QUESTIONS.md Q3
    # ---- Transversal EXG-CYC-023 : certifie=False -------------------------
    ("C35_conforme_degraded", dict(politique=P.DEGRADED), V.CONFORME, (), False, False),
    ("C36_conforme_bypass", dict(politique=P.BYPASS), V.CONFORME, (), False, False),
    ("C37_conforme_mode_degrade", dict(modes_degrades=("ECLAIRAGE_REDUIT",)), V.CONFORME, (), False, False),
    ("C38_block_avec_mode_degrade", dict(politique=P.BLOCK, modes_degrades=("CAMERA_SECOURS", "ECLAIRAGE_REDUIT")), V.CONFORME, (), False, False),
    # ---- Cascades multi-règles (secondaires non adjacents) ----------------
    ("C39_cascade_complete", dict(donnees_suffisantes=False, dossier_complet=False, anomalies=(ano(S.TO_REVIEW), ano(S.POSSIBLE_NEW_DAMAGE), ano(S.PERSISTENT_DIRT, classe=ClasseAnomalie.TACHE), ano(S.PRE_EXISTING))), V.ANALYSE_IMPOSSIBLE, (V.DOSSIER_INCOMPLET, V.A_VERIFIER, V.DIFFERENCE_APRES_LAVAGE, V.NOUVEAU_LAVAGE_RECOMMANDE, V.DEFAUT_PREEXISTANT), False, False),
    ("C40_r2_puis_r5", dict(dossier_complet=False, anomalies=(ano(S.PERSISTENT_DIRT, classe=ClasseAnomalie.TACHE),)), V.DOSSIER_INCOMPLET, (V.NOUVEAU_LAVAGE_RECOMMANDE,), False, False),
    ("C41_r3_puis_r6", dict(anomalies=(ano(S.LOW_CONFIDENCE, confiance=0.2), ano(S.PRE_EXISTING))), V.A_VERIFIER, (V.DEFAUT_PREEXISTANT,), True, True),
    ("C42_r4_puis_r6", dict(anomalies=(ano(S.POSSIBLE_NEW_DAMAGE), ano(S.PRE_EXISTING))), V.DIFFERENCE_APRES_LAVAGE, (V.DEFAUT_PREEXISTANT,), True, True),
    # ---- Détail faces non comparables -------------------------------------
    ("C43_une_seule_face_nc_listee", dict(faces={**faces_ok(), F.FLANC_DROIT: NC}), V.A_VERIFIER, (), True, True),
    ("C44_toutes_faces_nc", dict(faces={f: NC for f in F}), V.A_VERIFIER, (), True, True),
    # ---- Couverture faces incomplète (arbitrage tour 2, EXG-GEN-005) ------
    ("C45_quatre_faces_sur_cinq", dict(faces={f: e for f, e in faces_ok().items() if f is not F.SURFACES_HAUTES}), V.A_VERIFIER, (), True, True),
    ("C46_une_seule_face_presente", dict(faces={F.AVANT: faces_ok()[F.AVANT]}), V.A_VERIFIER, (), True, True),
    ("C47_face_manquante_et_pre_existing", dict(faces={f: e for f, e in faces_ok().items() if f is not F.ARRIERE}, anomalies=(ano(S.PRE_EXISTING),)), V.A_VERIFIER, (V.DEFAUT_PREEXISTANT,), True, True),
]

IDS = [c[0] for c in CAS]


@pytest.mark.parametrize("cas_id, surcharges, attendu, secondaires, certifie, revue", CAS, ids=IDS)
def test_table_de_cas(cas_id, surcharges, attendu, secondaires, certifie, revue):
    resultat = produire_verdict(entree(**surcharges))
    assert resultat.verdict is attendu, cas_id
    assert resultat.constats_secondaires == secondaires, cas_id
    assert resultat.certifie is certifie, cas_id
    assert resultat.revue_humaine_requise is revue, cas_id
    assert resultat.version_regles == "1.1.0", cas_id
    assert resultat.motifs, cas_id  # jamais de verdict sans motif


def test_taille_table_minimum_40():
    """L'oracle exige une table d'au moins 40 cas (MISSION §4.1)."""
    assert len(CAS) >= 40


def test_faces_non_comparables_listees():
    """C43 : la face fautive (et elle seule) est listée."""
    resultat = produire_verdict(entree(faces={**faces_ok(), F.FLANC_DROIT: NC}))
    assert resultat.faces_non_comparables == (F.FLANC_DROIT,)


def test_toutes_faces_non_comparables_listees():
    """C44 : les cinq faces non comparables sont toutes listées."""
    resultat = produire_verdict(entree(faces={f: NC for f in F}))
    assert set(resultat.faces_non_comparables) == set(F)


def test_face_absente_listee_avec_motif_couverture():
    """C45 : la face absente du mapping est réputée non comparable, listée,
    avec motif « couverture faces incomplète » (arbitrage tour 2)."""
    faces = {f: e for f, e in faces_ok().items() if f is not F.SURFACES_HAUTES}
    resultat = produire_verdict(entree(faces=faces))
    assert resultat.verdict is V.A_VERIFIER
    assert F.SURFACES_HAUTES in resultat.faces_non_comparables
    assert any("Couverture faces incomplète" in m for m in resultat.motifs)


def test_faces_vides_reste_analyse_impossible():
    """0 face → règle 1 (Q1), pas la règle 3."""
    resultat = produire_verdict(entree(faces={}))
    assert resultat.verdict is V.ANALYSE_IMPOSSIBLE
    assert resultat.certifie is False

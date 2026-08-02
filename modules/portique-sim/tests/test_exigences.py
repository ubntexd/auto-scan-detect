"""Les 5 EXG assignées à portique-sim, prouvées EN INTÉGRATION
(MISSION §3) : EXG-GEN-006, EXG-GEN-007 (voir aussi test_scenarios),
EXG-GEN-011, EXG-CYC-004, EXG-QLT-011."""

from __future__ import annotations

import pytest

from orchestrator import EtatDossier, EtatPortique


@pytest.mark.exigence("EXG-GEN-006")
def test_multi_images_multi_modalites(resultats):
    """Le passage traite PLUSIEURS images de PLUSIEURS modalités : 8 vues
    qc par scan (5 diffuses + structurées + contexte) ET la pile de 8
    images de phase de la chaîne déflectométrique, aux deux phases."""
    _, r = resultats["S1"]
    for phase in ("AVANT", "APRES"):
        vues = [
            e
            for e in r.journal
            if e.etape == "QC_VUE" and f" phase={phase} " in e.detail
        ]
        assert len(vues) == 8
        modalites = {e.detail.split("[")[1].split("]")[0] for e in vues}
        assert {"DIFFUSE_POLARISEE", "STRUCTUREE_H", "STRUCTUREE_V", "CONTEXTE"} <= modalites
        # La chaîne déflectométrique (8 images de phase) a tourné aussi.
        assert any(
            e.etape == "DEFLECTOMETRIE" and f" phase={phase} " in e.detail
            for e in r.journal
        )


@pytest.mark.exigence("EXG-GEN-007")
def test_ordre_qc_avant_analyse_au_journal(resultats):
    """L'ordre qc AVANT analyse est vérifié AU JOURNAL (pas seulement par
    construction) : premier QC_VUE < première DEFLECTOMETRIE < première
    FUSION < premier VERDICT, pour S1."""
    _, r = resultats["S1"]
    premier = {
        etape: min(e.seq for e in r.journal if e.etape == etape)
        for etape in ("QC_VUE", "DEFLECTOMETRIE", "FUSION", "VERDICT")
    }
    assert (
        premier["QC_VUE"]
        < premier["DEFLECTOMETRIE"]
        < premier["FUSION"]
        < premier["VERDICT"]
    )


@pytest.mark.exigence("EXG-GEN-011")
def test_s4_recalage_degrade_jamais_affirmatif(resultats):
    """S4 : score de recalage sous le seuil → verdict SUSPENDU côté machine
    (EmettreVerdictSuspendu) et A_VERIFIER côté table de décision, face
    FLANC_DROIT NON_COMPARABLE — jamais de verdict affirmatif."""
    _, r = resultats["S4"]
    d = r.dossiers[0]
    # La face bruitée est NON_COMPARABLE, résidu exposé (EXG-IA-031).
    from detect_fuse import FaceVehicule

    rec = d.recalages[FaceVehicule.FLANC_DROIT]
    assert rec.comparable is False
    assert rec.motif is not None
    # La machine a émis un verdict SUSPENDU (garde score_recalage_suffisant).
    actions_comparaison = [
        type(a).__name__
        for t in d.transitions
        if t.evenement.value == "COMPARAISON_TERMINEE"
        for a in t.actions
    ]
    assert "EmettreVerdictSuspendu" in actions_comparaison
    assert "EmettreVerdict" not in actions_comparaison
    # Table de décision : A_VERIFIER, revue humaine, face non comparable.
    assert d.verdict.verdict.value == "A_VERIFIER"
    assert d.verdict.revue_humaine_requise is True
    assert "FLANC_DROIT" in [f.value for f in d.verdict.faces_non_comparables]
    assert d.verdict.verdict.value not in ("CONFORME",)


@pytest.mark.exigence("EXG-CYC-004")
def test_s7_deux_dossiers_entrelaces_portique_ready(resultats):
    """S7 : le portique redevient READY pendant que le dossier A vit en
    WAITING_AFTER ; un second dossier B est créé, mené au bout, puis A est
    repris et conclu — deux automates réellement DISTINCTS."""
    _, r = resultats["S7"]
    assert len(r.dossiers) == 2
    a, b = r.dossiers

    # Jalons dans le journal ordonné.
    def seq_premiere(etape: str, contient: str) -> int:
        return min(
            e.seq for e in r.journal if e.etape == etape and contient in e.detail
        )

    seq_a_waiting = seq_premiere("TRANSITION_DOSSIER", "D0 AVANT_EN_COURS --VEHICULE_SORTI--> WAITING_AFTER")
    seq_portique_ready = seq_premiere("TRANSITION_PORTIQUE", "WASH_AUTHORIZED --VEHICULE_SORTI--> READY")
    seq_b_cree = seq_premiere("DOSSIER_CREE", "D1")
    seq_a_repris = seq_premiere("TRANSITION_DOSSIER", "D0 WAITING_AFTER --SCAN_APRES--> AFTER_PROCESSING")
    seq_b_verdict = seq_premiere("VERDICT", "D1")
    seq_a_verdict = seq_premiere("VERDICT", "D0")

    # Le portique est libéré (READY) AVANT la création du dossier B, et le
    # dossier A n'est repris qu'APRÈS : il a vécu en WAITING_AFTER pendant
    # tout le passage de B (dossiers entrelacés).
    assert seq_portique_ready < seq_b_cree  # portique libéré avant B
    assert seq_a_waiting < seq_b_cree  # A vit déjà en WAITING_AFTER
    assert seq_b_cree < seq_b_verdict < seq_a_repris < seq_a_verdict

    # Les deux dossiers aboutissent, chacun avec son verdict.
    assert a.etat_final is EtatDossier.REPORT_READY
    assert b.etat_final is EtatDossier.REPORT_READY
    assert a.verdict.verdict.value == "CONFORME"
    assert b.verdict.verdict.value == "CONFORME"


@pytest.mark.exigence("EXG-QLT-011")
def test_s3_vue_degeneree_dossier_incomplet_jamais_certifie(resultats):
    """S3 : vue obligatoire 0×0 au scan AVANT → qc INVALIDE (vrai module),
    dossier clos incomplet (CLOS_INCOMPLET), verdict DOSSIER_INCOMPLET,
    JAMAIS certifié."""
    _, r = resultats["S3"]
    d = r.dossiers[0]
    assert d.statut_qc_avant is not None
    assert d.statut_qc_avant.complet is False
    assert "FLANC_DROIT" in d.statut_qc_avant.vues_invalides
    # La machine a marqué puis clos le dossier incomplet.
    assert d.etat_final is EtatDossier.CLOS_INCOMPLET
    actions = [
        type(a).__name__ for t in d.transitions for a in t.actions
    ] + [
        type(a).__name__ for t in r.transitions_portique for a in t.actions
    ]
    assert "MarquerDossierIncomplet" in actions
    assert "CloreDossierIncomplet" in actions
    # Verdict DOSSIER_INCOMPLET, jamais certifié.
    assert d.verdict.verdict.value == "DOSSIER_INCOMPLET"
    assert d.verdict.certifie is False


def test_s5_transition_interdite_geree(resultats):
    """S5 : VehicleLeft en plein SCANNING_SWEEP → TransitionInterdite levée
    par la machine réelle, ATTRAPÉE et journalisée par le banc ; dossier non
    complet, aucun verdict affirmatif."""
    _, r = resultats["S5"]
    d = r.dossiers[0]
    assert len(r.anomalies_logicielles) == 1
    anomalie = r.anomalies_logicielles[0]
    assert anomalie.code == "TRANSITION_INTERDITE"
    assert anomalie.etat == EtatPortique.SCANNING_SWEEP.value
    assert anomalie.evenement == "VEHICULE_SORTI"
    assert d.complet is False
    assert d.avorte is True
    assert d.verdict.verdict.value == "ANALYSE_IMPOSSIBLE"
    assert d.verdict.certifie is False
    assert any(e.etape == "ANOMALIE_LOGICIELLE" for e in r.journal)

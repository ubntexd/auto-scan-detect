"""Oracle des scénarios S1–S7 (MISSION §2/§4) : verdict attendu, journal
prouvant l'ordre qc → fusion → verdict, transitions légales uniquement,
déterminisme du rejeu."""

from __future__ import annotations

import pytest

from orchestrator import PAIRES_LEGALES_DOSSIER, PAIRES_LEGALES_PORTIQUE
from portique_sim import config_defaut, rejouer_passage, scenario_s2

ATTENDUS = {
    "S1": "CONFORME",
    "S2": "DIFFERENCE_APRES_LAVAGE",
    "S3": "DOSSIER_INCOMPLET",
    "S4": "A_VERIFIER",
    "S5": "ANALYSE_IMPOSSIBLE",
    "S6": "NOUVEAU_LAVAGE_RECOMMANDE",
    "S7": "CONFORME",
}


# ---------------------------------------------------------------------------
# Verdicts attendus (oracle §4)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("nom", sorted(ATTENDUS))
def test_verdict_attendu(resultats, nom):
    scenario, resultat = resultats[nom]
    assert resultat.verdict is not None, f"{nom} : aucun verdict produit"
    assert resultat.verdict.verdict.value == ATTENDUS[nom]
    if scenario.verdicts_attendus:
        assert tuple(
            d.verdict.verdict.value for d in resultat.dossiers
        ) == scenario.verdicts_attendus


def test_s1_conforme_certifie(resultats):
    _, r = resultats["S1"]
    v = r.dossiers[0].verdict
    assert v.certifie is True
    assert v.revue_humaine_requise is False
    assert v.faces_non_comparables == ()
    assert r.dossiers[0].anomalies_triees == ()


def test_s2_difference_apres_lavage_revue_humaine(resultats):
    """S2 : bosse détectée par la VRAIE chaîne déflectométrique à l'APRÈS
    seulement → POSSIBLE_NEW_DAMAGE → revue humaine obligatoire."""
    _, r = resultats["S2"]
    d = r.dossiers[0]
    assert d.verdict.revue_humaine_requise is True
    # La bosse est absente à l'AVANT et détectée à l'APRÈS.
    assert len(d.fusion_avant.anomalies) == 0
    assert len(d.fusion_apres.anomalies) == 1
    anomalie, statut = d.anomalies_triees[0]
    assert anomalie.classe.value == "BOSSE"
    assert statut.value == "POSSIBLE_NEW_DAMAGE"


def test_s6_salissure_persistante(resultats):
    """S6 : la salissure AVANT est appariée (zones, recalage réel) à la
    salissure APRÈS → PERSISTENT_DIRT → NOUVEAU_LAVAGE_RECOMMANDE."""
    _, r = resultats["S6"]
    d = r.dossiers[0]
    statuts = [s.value for _, s in d.anomalies_triees]
    assert "PERSISTENT_DIRT" in statuts
    assert d.verdict.verdict.value == "NOUVEAU_LAVAGE_RECOMMANDE"


def test_version_regles_presente(resultats):
    """EXG-IA-042 : chaque verdict porte la version des règles."""
    for _, r in resultats.values():
        for d in r.dossiers:
            assert d.verdict is not None
            assert d.verdict.version_regles


# ---------------------------------------------------------------------------
# EXG-GEN-007 — le journal PROUVE l'ordre qc → fusion → verdict
# ---------------------------------------------------------------------------


@pytest.mark.exigence("EXG-GEN-007")
@pytest.mark.parametrize("nom", ["S1", "S2", "S4", "S6", "S7"])
def test_journal_ordre_qc_fusion_verdict(resultats, nom):
    _, r = resultats[nom]
    seq_qc = [e.seq for e in r.journal if e.etape == "QC_VUE"]
    seq_fusion = [e.seq for e in r.journal if e.etape == "FUSION"]
    seq_verdict = [e.seq for e in r.journal if e.etape == "VERDICT"]
    assert seq_qc and seq_fusion and seq_verdict
    # Tout contrôle qc d'une phase précède la fusion de cette phase : ici,
    # plus fort — le premier qc précède toute fusion, et toute fusion
    # précède tout verdict du même dossier.
    assert min(seq_qc) < min(seq_fusion)
    for nom_dossier in {e.detail.split()[0] for e in r.journal if e.etape == "VERDICT"}:
        fus = [
            e.seq
            for e in r.journal
            if e.etape == "FUSION" and e.detail.startswith(nom_dossier + " ")
        ]
        ver = [
            e.seq
            for e in r.journal
            if e.etape == "VERDICT" and e.detail.startswith(nom_dossier + " ")
        ]
        qc = [
            e.seq
            for e in r.journal
            if e.etape == "QC_VUE" and e.detail.startswith(nom_dossier + " ")
        ]
        assert max(qc) < min(ver)
        if fus:
            assert max(qc) > 0 and min(qc) < min(fus) < min(ver)
            assert max(fus) < min(ver)


@pytest.mark.exigence("EXG-GEN-007")
def test_qc_avant_analyse_par_phase(resultats):
    """Dans S1, le qc de CHAQUE phase précède la fusion de la même phase."""
    _, r = resultats["S1"]
    for phase in ("AVANT", "APRES"):
        qc = [
            e.seq
            for e in r.journal
            if e.etape == "QC_VUE" and f" phase={phase} " in e.detail
        ]
        fusion = [
            e.seq
            for e in r.journal
            if e.etape == "FUSION" and f" phase={phase} " in e.detail
        ]
        assert qc and fusion
        assert max(qc) < min(fusion)


# ---------------------------------------------------------------------------
# Transitions légales uniquement (matrice §20.2, EXG-CYC-001)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("nom", sorted(ATTENDUS))
def test_transitions_legales(resultats, nom):
    _, r = resultats[nom]
    for t in r.transitions_portique:
        assert (t.etat_courant, t.evenement) in PAIRES_LEGALES_PORTIQUE
    for d in r.dossiers:
        for t in d.transitions:
            assert (t.etat_courant, t.evenement) in PAIRES_LEGALES_DOSSIER


# ---------------------------------------------------------------------------
# Déterminisme (oracle §4) : deux rejeux → traces identiques
# ---------------------------------------------------------------------------


def test_determinisme_deux_rejeux():
    config = config_defaut()
    r1 = rejouer_passage(scenario_s2(), config)
    r2 = rejouer_passage(scenario_s2(), config)
    assert r1.journal == r2.journal
    assert r1.journal_site == r2.journal_site
    assert [t.enregistrement for t in r1.transitions_portique] == [
        t.enregistrement for t in r2.transitions_portique
    ]
    assert r1.verdict.verdict is r2.verdict.verdict
    assert r1.verdict.motifs == r2.verdict.motifs

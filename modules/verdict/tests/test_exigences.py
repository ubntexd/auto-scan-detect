"""§3 — chaque exigence assignée est couverte par au moins un test marqué
@pytest.mark.exigence("EXG-...")."""

import ast
import pathlib

import pytest

import verdict
from verdict import (
    EtatFace,
    FaceVehicule,
    PolitiqueDefaillance,
    StatutAnomalie,
    Verdict,
    produire_verdict,
)
from conftest import ano, entree, faces_ok

SRC = pathlib.Path(verdict.__file__).resolve().parent


# ---------------------------------------------------------------------------
# EXG-IA-041 — règles explicites, versionnées, jamais apprises
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-IA-041")
def test_version_regles_exposee_par_le_module():
    """VERSION_REGLES est une constante du module, exposée publiquement."""
    assert verdict.VERSION_REGLES == "1.1.0"
    assert isinstance(verdict.VERSION_REGLES, str)


@pytest.mark.exigence("EXG-IA-041")
def test_aucune_logique_apprise_ni_dependance_externe():
    """Le code de production n'importe que la stdlib (aucun ML, aucun
    framework) et n'utilise ni E/S, ni horloge, ni aléa."""
    interdits = {
        "torch", "tensorflow", "sklearn", "keras", "onnx", "numpy",
        "random", "secrets", "time", "datetime", "os", "sys", "io",
        "pathlib", "socket", "subprocess", "requests", "urllib",
    }
    for fichier in SRC.glob("*.py"):
        arbre = ast.parse(fichier.read_text(encoding="utf-8"))
        for noeud in ast.walk(arbre):
            if isinstance(noeud, ast.Import):
                modules = [a.name.split(".")[0] for a in noeud.names]
            elif isinstance(noeud, ast.ImportFrom):
                modules = [(noeud.module or "").split(".")[0]]
            else:
                continue
            for m in modules:
                assert m not in interdits, f"{fichier.name} importe {m}"


# ---------------------------------------------------------------------------
# EXG-IA-042 — version_regles dans chaque résultat
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-IA-042")
def test_version_regles_dans_chaque_resultat():
    entrees = [
        entree(),
        entree(donnees_suffisantes=False),
        entree(dossier_complet=False),
        entree(anomalies=(ano(StatutAnomalie.POSSIBLE_NEW_DAMAGE),)),
        entree(politique=PolitiqueDefaillance.BYPASS),
    ]
    for e in entrees:
        assert produire_verdict(e).version_regles == verdict.VERSION_REGLES


# ---------------------------------------------------------------------------
# EXG-GEN-011 — jamais de verdict affirmatif sans données suffisantes
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-GEN-011")
def test_donnees_insuffisantes_analyse_impossible():
    r = produire_verdict(entree(donnees_suffisantes=False))
    assert r.verdict is Verdict.ANALYSE_IMPOSSIBLE


@pytest.mark.exigence("EXG-GEN-011")
def test_pipeline_incomplet_analyse_impossible():
    """Aucune face produite par le pipeline → ANALYSE_IMPOSSIBLE (Q1)."""
    r = produire_verdict(entree(faces={}))
    assert r.verdict is Verdict.ANALYSE_IMPOSSIBLE


@pytest.mark.exigence("EXG-GEN-011")
def test_regle_1_prime_sur_tout_meme_anomalies_graves():
    r = produire_verdict(
        entree(
            donnees_suffisantes=False,
            anomalies=(ano(StatutAnomalie.POSSIBLE_NEW_DAMAGE),),
        )
    )
    assert r.verdict is Verdict.ANALYSE_IMPOSSIBLE
    assert Verdict.DIFFERENCE_APRES_LAVAGE in r.constats_secondaires


# ---------------------------------------------------------------------------
# EXG-QLT-011 — vues obligatoires invalides / dossier incomplet :
# DOSSIER_INCOMPLET, et JAMAIS certifié (tour 2)
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-QLT-011")
def test_vues_invalides_dossier_incomplet():
    for e in (entree(vues_obligatoires_valides=False), entree(dossier_complet=False)):
        r = produire_verdict(e)
        assert r.verdict is Verdict.DOSSIER_INCOMPLET
        assert r.certifie is False  # volet « ni certifié » (tour 2, point 1)


@pytest.mark.exigence("EXG-QLT-011")
def test_analyse_impossible_jamais_certifiee():
    """Arbitrage gardien tour 2 : certifier une analyse impossible n'a pas
    de sens — certifie=False aussi pour ANALYSE_IMPOSSIBLE."""
    for e in (entree(donnees_suffisantes=False), entree(faces={})):
        r = produire_verdict(e)
        assert r.verdict is Verdict.ANALYSE_IMPOSSIBLE
        assert r.certifie is False


# ---------------------------------------------------------------------------
# EXG-IA-025 — anomalies incertaines ou non triées → revue humaine
# (A_VERIFIER) ; DETECTED/CONFIRMED inclus depuis l'arbitrage tour 2 (Q3)
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-IA-025")
def test_statuts_incertains_ou_non_tries_a_verifier():
    for statut in (
        StatutAnomalie.TO_REVIEW,
        StatutAnomalie.LOW_CONFIDENCE,
        StatutAnomalie.DETECTED,
        StatutAnomalie.CONFIRMED,
    ):
        r = produire_verdict(entree(anomalies=(ano(statut),)))
        assert r.verdict is Verdict.A_VERIFIER
        assert r.revue_humaine_requise is True


# ---------------------------------------------------------------------------
# EXG-IA-033 — face non comparable → jamais CONFORME, faces listées
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-IA-033")
def test_face_non_comparable_a_verifier_et_listee():
    faces = {**faces_ok(), FaceVehicule.FLANC_GAUCHE: EtatFace(True, False)}
    r = produire_verdict(entree(faces=faces))
    assert r.verdict is Verdict.A_VERIFIER
    assert r.faces_non_comparables == (FaceVehicule.FLANC_GAUCHE,)
    assert any("FLANC_GAUCHE" in m for m in r.motifs)


@pytest.mark.exigence("EXG-IA-033")
def test_recalage_sous_seuil_vaut_non_comparable():
    """score_recalage_ok=False ⇒ face non comparable (contrat verdict.schema,
    QUESTIONS.md Q2)."""
    faces = {**faces_ok(), FaceVehicule.ARRIERE: EtatFace(False, True)}
    r = produire_verdict(entree(faces=faces))
    assert r.verdict is Verdict.A_VERIFIER
    assert FaceVehicule.ARRIERE in r.faces_non_comparables


# ---------------------------------------------------------------------------
# EXG-IA-040 — DIFFERENCE_APRES_LAVAGE : revue humaine + non-responsabilité
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-IA-040")
def test_difference_apres_lavage_revue_obligatoire_et_motif():
    r = produire_verdict(entree(anomalies=(ano(StatutAnomalie.POSSIBLE_NEW_DAMAGE),)))
    assert r.verdict is Verdict.DIFFERENCE_APRES_LAVAGE
    assert r.revue_humaine_requise is True
    assert any("responsabilité" in m for m in r.motifs)


# ---------------------------------------------------------------------------
# EXG-CYC-023 — mode dégradé ⇒ jamais certifié, mention dans motifs
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-CYC-023")
def test_politique_degradee_jamais_certifie():
    for politique in (PolitiqueDefaillance.DEGRADED, PolitiqueDefaillance.BYPASS):
        r = produire_verdict(entree(politique=politique))
        assert r.certifie is False
        assert any(politique.value in m for m in r.motifs)


@pytest.mark.exigence("EXG-CYC-023")
def test_modes_degrades_jamais_certifie_et_mentionnes():
    r = produire_verdict(entree(modes_degrades=("ECLAIRAGE_REDUIT",)))
    assert r.certifie is False
    assert any("ECLAIRAGE_REDUIT" in m for m in r.motifs)


@pytest.mark.exigence("EXG-CYC-023")
def test_nominal_block_certifie():
    """Contre-cas : BLOCK sans mode dégradé → certifié."""
    r = produire_verdict(entree())
    assert r.certifie is True

"""EXG-QLT-010 (enum du contrat + règle du pire) et oracle §4.7 / EXG-QLT-012."""

from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

import synth
from qc import MetaVue, QcConfig, StatutVue, controler_vue, pire_statut

RACINE_DEPOT = pathlib.Path(__file__).resolve().parents[3]
SCHEMA_ENUMS = RACINE_DEPOT / "contracts" / "schemas" / "enums.schema.json"


@pytest.mark.exigence("EXG-QLT-010")
def test_statut_vue_valeurs_exactes_du_contrat():
    contrat = json.loads(SCHEMA_ENUMS.read_text(encoding="utf-8"))
    attendues = contrat["$defs"]["StatutVue"]["enum"]
    assert sorted(s.value for s in StatutVue) == sorted(attendues)
    assert attendues == [
        "VALIDE",
        "ACCEPTABLE_AVEC_RESERVE",
        "INVALIDE",
        "A_REPRENDRE",
    ]


@pytest.mark.exigence("EXG-QLT-010")
def test_regle_du_pire_statut():
    v, r, ar, inv = (
        StatutVue.VALIDE,
        StatutVue.ACCEPTABLE_AVEC_RESERVE,
        StatutVue.A_REPRENDRE,
        StatutVue.INVALIDE,
    )
    assert pire_statut([]) == v
    assert pire_statut([v, v]) == v
    assert pire_statut([v, r]) == r
    assert pire_statut([r, ar, v]) == ar
    assert pire_statut([ar, inv, r]) == inv
    assert pire_statut([inv, v]) == inv


@pytest.mark.exigence("EXG-QLT-012")
def test_chaque_controle_execute_laisse_sa_mesure_meme_quand_il_passe():
    """Oracle §4.7 : vue parfaite → statut VALIDE, mais TOUTES les mesures présentes."""
    image = synth.image_bruitee()
    donnees = image.tobytes()
    meta = MetaVue(
        nom_vue="AVANT_DIFFUSE",
        iso=200,
        sha256_annonce=hashlib.sha256(donnees).hexdigest(),
        donnees=donnees,
        reference=image.copy(),
    )
    resultat = controler_vue(image, meta, QcConfig())
    assert resultat.statut == StatutVue.VALIDE
    assert set(resultat.controles) == {
        "fichier_corrompu",
        "iso",
        "flou",
        "surexposition",
        "sousexposition",
        "optique_masquee",
    }
    assert resultat.controles["flou"] > 0.0
    assert resultat.controles["surexposition"] == 0.0
    assert resultat.controles["sousexposition"] == 0.0
    assert resultat.controles["iso"] == 200
    assert resultat.controles["optique_masquee"] == pytest.approx(0.0)
    assert resultat.controles["fichier_corrompu"]["conforme"] is True


@pytest.mark.exigence("EXG-QLT-012")
def test_mesures_presentes_aussi_quand_des_controles_echouent():
    image = synth.avec_patch_sature(synth.image_bruitee(), 300)
    resultat = controler_vue(image, MetaVue(nom_vue="VUE", iso=800), QcConfig())
    assert resultat.statut == StatutVue.INVALIDE
    assert resultat.controles["surexposition"] == pytest.approx(3.0)
    assert resultat.controles["iso"] == 800
    assert "flou" in resultat.controles and "sousexposition" in resultat.controles


def test_controles_non_executables_absents():
    """image=None → seuls les contrôles exécutables laissent une mesure."""
    resultat = controler_vue(None, MetaVue(nom_vue="VUE", iso=100), QcConfig())
    assert set(resultat.controles) == {"fichier_corrompu", "iso"}

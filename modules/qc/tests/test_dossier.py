"""Oracle §4.6 — statut_dossier (EXG-QLT-011), à partir de vraies vues."""

from __future__ import annotations

import pytest

import synth
from qc import MetaVue, QcConfig, StatutVue, controler_vue, statut_dossier

CONFIG = QcConfig()


def _resultats():
    bonne = synth.image_bruitee()
    sombre = synth.avec_pixels_noirs(synth.image_bruitee(graine=7), 2500, valeur=1)
    return [
        controler_vue(bonne, MetaVue(nom_vue="AVANT_DIFFUSE"), CONFIG),
        controler_vue(sombre, MetaVue(nom_vue="ARRIERE_DIFFUSE"), CONFIG),
    ]


@pytest.mark.exigence("EXG-QLT-011")
def test_vue_obligatoire_invalide_dossier_non_certifiable():
    resultats = _resultats()
    assert resultats[1].statut == StatutVue.INVALIDE  # pré-condition
    dossier = statut_dossier(resultats, ["AVANT_DIFFUSE", "ARRIERE_DIFFUSE"])
    assert dossier.complet is False
    assert dossier.certifiable is False
    assert dossier.vues_invalides == ("ARRIERE_DIFFUSE",)
    assert dossier.vues_manquantes == ()


@pytest.mark.exigence("EXG-QLT-011")
def test_meme_vue_invalide_non_obligatoire_dossier_complet():
    dossier = statut_dossier(_resultats(), ["AVANT_DIFFUSE"])
    assert dossier.complet is True
    assert dossier.certifiable is True
    assert dossier.vues_invalides == ()


@pytest.mark.exigence("EXG-QLT-011")
def test_vue_obligatoire_manquante_dossier_non_certifiable():
    dossier = statut_dossier(_resultats(), ["AVANT_DIFFUSE", "CONTEXTE"])
    assert dossier.complet is False
    assert dossier.certifiable is False
    assert dossier.vues_manquantes == ("CONTEXTE",)


def test_vue_obligatoire_a_reprendre_complet_mais_non_certifiable():
    reference = synth.image_bruitee()
    voilee = (reference.astype(float) * 0.80).astype("uint8")
    resultat = controler_vue(
        voilee, MetaVue(nom_vue="AVANT_DIFFUSE", reference=reference), CONFIG
    )
    assert resultat.statut == StatutVue.A_REPRENDRE  # pré-condition
    dossier = statut_dossier([resultat], ["AVANT_DIFFUSE"])
    assert dossier.complet is True
    assert dossier.certifiable is False
    assert dossier.vues_a_reprendre == ("AVANT_DIFFUSE",)


def test_doublon_de_vue_garde_le_pire_statut():
    bonne = controler_vue(
        synth.image_bruitee(), MetaVue(nom_vue="AVANT_DIFFUSE"), CONFIG
    )
    invalide = controler_vue(None, MetaVue(nom_vue="AVANT_DIFFUSE"), CONFIG)
    dossier = statut_dossier([bonne, invalide], ["AVANT_DIFFUSE"])
    assert dossier.complet is False
    assert dossier.vues_invalides == ("AVANT_DIFFUSE",)

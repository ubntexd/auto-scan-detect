"""Oracle §4.2 et §4.3 (partie image sombre) — expositions.

Le §4.2 teste DEUX configs différentes pour prouver qu'aucun seuil
n'est en dur : la même image bascule ou non selon la config.
"""

from __future__ import annotations

import pytest

import synth
from qc import MetaVue, QcConfig, StatutVue, controler_vue

META = MetaVue(nom_vue="VUE")


def _statut(image, config):
    return controler_vue(image, META, config).statut


@pytest.mark.exigence("EXG-QLT-010")
@pytest.mark.parametrize("pct_max", [2.0, 5.0])
def test_surexposition_bascule_exactement_au_seuil_configure(pct_max):
    base = synth.image_bruitee()  # 100x100 = 10 000 pixels, aucun sature
    config = QcConfig(pct_surexposition_max=pct_max)
    au_seuil = int(base.size * pct_max / 100)  # pct == seuil → passe (strict >)
    assert _statut(synth.avec_patch_sature(base, au_seuil), config) == StatutVue.VALIDE
    assert (
        _statut(synth.avec_patch_sature(base, au_seuil + 1), config)
        == StatutVue.INVALIDE
    )


def test_surexposition_meme_image_deux_configs_differentes():
    """201 px saturés/10 000 : INVALIDE à 2 %, VALIDE à 5 % → aucun seuil en dur."""
    image = synth.avec_patch_sature(synth.image_bruitee(), 201)
    assert _statut(image, QcConfig(pct_surexposition_max=2.0)) == StatutVue.INVALIDE
    assert _statut(image, QcConfig(pct_surexposition_max=5.0)) == StatutVue.VALIDE


def test_seuil_saturation_lui_meme_configurable():
    """Pixels à 240 : saturés si seuil_saturation=235, pas si 250."""
    image = synth.avec_patch_sature(synth.image_bruitee(), 300, valeur=240)
    assert _statut(image, QcConfig(seuil_saturation=250.0)) == StatutVue.VALIDE
    assert _statut(image, QcConfig(seuil_saturation=235.0)) == StatutVue.INVALIDE


@pytest.mark.exigence("EXG-QLT-010")
@pytest.mark.parametrize("pct_max", [5.0, 10.0])
def test_sousexposition_bascule_exactement_au_seuil_configure(pct_max):
    base = synth.image_bruitee()  # aucun pixel <= 5
    config = QcConfig(pct_sousexposition_max=pct_max)
    au_seuil = int(base.size * pct_max / 100)
    assert _statut(synth.avec_pixels_noirs(base, au_seuil), config) == StatutVue.VALIDE
    assert (
        _statut(synth.avec_pixels_noirs(base, au_seuil + 1), config)
        == StatutVue.INVALIDE
    )


def test_image_sombre_invalide():
    """Oracle §4.3 : image majoritairement sombre → INVALIDE."""
    sombre = synth.avec_pixels_noirs(synth.image_bruitee(), 2500, valeur=2)
    resultat = controler_vue(sombre, META, QcConfig())
    assert resultat.statut == StatutVue.INVALIDE
    assert resultat.controles["sousexposition"] == pytest.approx(25.0)

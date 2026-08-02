"""Répétabilité de pose avant/après (EXG-PHY-048) — cas aux bornes."""

from __future__ import annotations

import pytest

from registration import Pose, RecalageConfig, verifier_repetabilite

CONFIG = RecalageConfig()
ORIGINE = Pose(x_mm=0.0, y_mm=0.0, lacet_deg=0.0)


@pytest.mark.exigence("EXG-PHY-048")
def test_borne_50_mm_exact_conforme():
    assert verifier_repetabilite(
        ORIGINE, Pose(x_mm=50.0, y_mm=50.0, lacet_deg=0.0), CONFIG
    )


@pytest.mark.exigence("EXG-PHY-048")
def test_50_virgule_1_mm_non_conforme():
    assert not verifier_repetabilite(
        ORIGINE, Pose(x_mm=50.1, y_mm=0.0, lacet_deg=0.0), CONFIG
    )
    assert not verifier_repetabilite(
        ORIGINE, Pose(x_mm=0.0, y_mm=50.1, lacet_deg=0.0), CONFIG
    )


@pytest.mark.exigence("EXG-PHY-048")
def test_borne_lacet_1_5_deg():
    assert verifier_repetabilite(
        ORIGINE, Pose(x_mm=0.0, y_mm=0.0, lacet_deg=1.5), CONFIG
    )
    assert not verifier_repetabilite(
        ORIGINE, Pose(x_mm=0.0, y_mm=0.0, lacet_deg=1.51), CONFIG
    )


@pytest.mark.exigence("EXG-PHY-048")
def test_ecarts_signes_et_enroulement_du_lacet():
    assert verifier_repetabilite(
        Pose(x_mm=100.0, y_mm=-30.0, lacet_deg=359.5),
        Pose(x_mm=60.0, y_mm=10.0, lacet_deg=0.5),  # Δlacet réel = 1°
        CONFIG,
    )
    assert not verifier_repetabilite(
        Pose(x_mm=0.0, y_mm=0.0, lacet_deg=-40.0),
        Pose(x_mm=0.0, y_mm=0.0, lacet_deg=-42.0),
        CONFIG,
    )


@pytest.mark.exigence("EXG-PHY-048")
def test_seuils_configurables_pas_en_dur():
    config = RecalageConfig(ecart_position_max_mm=10.0, ecart_lacet_max_deg=0.5)
    assert not verifier_repetabilite(
        ORIGINE, Pose(x_mm=20.0, y_mm=0.0, lacet_deg=0.0), config
    )
    assert verifier_repetabilite(
        ORIGINE, Pose(x_mm=9.0, y_mm=9.0, lacet_deg=0.4), config
    )

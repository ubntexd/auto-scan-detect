"""EXG-ECL-022 / 023 / 026 — chaîne reconstruct."""

from __future__ import annotations

import inspect

import numpy as np
import pytest

from deflectometry import DeflectoConfig, QualitePixel, detect_bumps, reconstruct
from tests.synth import synthesize_scene


@pytest.mark.exigence("EXG-ECL-022")
def test_orientations_h_et_v_combinees(config_nomimal: DeflectoConfig) -> None:
    images, _ = synthesize_scene(
        128,
        128,
        config_nomimal,
        bumps=[((64.0, 64.0), 0.3, 20.0)],
        seed=1,
    )
    result = reconstruct(images, config_nomimal)
    assert result.phase_h.shape == (128, 128)
    assert result.phase_v.shape == (128, 128)
    assert result.pente_x.shape == result.pente_y.shape == (128, 128)
    # Les deux orientations contribuent : modulation = max(mod_h, mod_v) > 0
    assert float(result.modulation.mean()) > 0.1
    # Courbure non nulle au centre de la bosse
    assert abs(float(result.courbure[64, 64])) > config_nomimal.seuil_courbure_abs


@pytest.mark.exigence("EXG-ECL-023")
def test_detect_bumps_ne_lit_que_courbure_et_qualite() -> None:
    sig = inspect.signature(detect_bumps)
    params = list(sig.parameters)
    assert params == ["courbure", "qualite", "config"]


@pytest.mark.exigence("EXG-ECL-023")
def test_chaine_phase_pente_courbure(config_nomimal: DeflectoConfig) -> None:
    images, z = synthesize_scene(
        96,
        96,
        config_nomimal,
        bumps=[((48.0, 48.0), 0.3, 20.0)],
        seed=2,
    )
    result = reconstruct(images, config_nomimal)
    assert result.phase_h is not None and result.pente_x is not None
    assert result.courbure is not None
    # Signe : bosse positive → courbure centrale négative (∇²z < 0 au sommet)
    assert float(result.courbure[48, 48]) < 0


@pytest.mark.exigence("EXG-ECL-026")
def test_carte_qualite_modulation(config_nomimal: DeflectoConfig) -> None:
    images, _ = synthesize_scene(64, 64, config_nomimal, bumps=[], seed=3)
    # Zone sombre : intensités ≈ 0 → modulation nulle
    images[:, 10:30, 10:30] = 0.0
    result = reconstruct(images, config_nomimal)
    assert set(np.unique(result.qualite)).issubset(
        {int(QualitePixel.EXPLOITABLE), int(QualitePixel.NON_EXPLOITABLE)}
    )
    assert np.all(
        result.qualite[10:30, 10:30] == int(QualitePixel.NON_EXPLOITABLE)
    )

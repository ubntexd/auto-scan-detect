"""Oracle §4 — six cas synthétiques + exigences associées."""

from __future__ import annotations

import numpy as np
import pytest

from deflectometry import (
    BumpZone,
    DeflectoConfig,
    QualitePixel,
    detect_bumps,
    reconstruct,
)
from tests.synth import synthesize_scene


def _centre(zone: BumpZone) -> tuple[float, float]:
    x, y, w, h = zone.bbox_px
    return x + w / 2.0, y + h / 2.0


@pytest.mark.exigence("EXG-ECL-025")
@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.exigence("EXG-IA-017")
def test_oracle_cas_nominal(config_nomimal: DeflectoConfig) -> None:
    """Bosse 20 mm / 0,3 mm → exactement 1 zone, position ±5 px, profondeur ±30 %."""
    h = w = 160
    cx = cy = 80.0
    images, _ = synthesize_scene(
        h,
        w,
        config_nomimal,
        bumps=[((cx, cy), 0.3, 20.0)],
        seed=10,
    )
    result = reconstruct(images, config_nomimal)
    zones = detect_bumps(result.courbure, result.qualite, config_nomimal)
    assert len(zones) == 1
    z0 = zones[0]
    ex, ey = _centre(z0)
    assert abs(ex - cx) <= 5.0
    assert abs(ey - cy) <= 5.0
    assert abs(z0.profondeur_estimee_mm - 0.3) / 0.3 <= 0.30
    assert 0.0 <= z0.score <= 1.0
    assert z0.confirmee_par_deflectometrie is True


@pytest.mark.exigence("EXG-ECL-025")
@pytest.mark.parametrize("noise_std", [0.0, 0.01, 0.02])
def test_oracle_cas_nul(
    config_nomimal: DeflectoConfig, noise_std: float
) -> None:
    """Surface plane + bruit → zéro détection (3 niveaux)."""
    images, _ = synthesize_scene(
        128,
        128,
        config_nomimal,
        bumps=[],
        seed=20 + int(noise_std * 1000),
        noise_std=noise_std,
    )
    result = reconstruct(images, config_nomimal)
    zones = detect_bumps(result.courbure, result.qualite, config_nomimal)
    assert zones == []


@pytest.mark.exigence("EXG-ECL-025")
def test_oracle_cas_limite(config_nomimal: DeflectoConfig) -> None:
    """Bosse 10 mm / 0,15 mm → pas de détection OU score < 0,5."""
    images, _ = synthesize_scene(
        160,
        160,
        config_nomimal,
        bumps=[((80.0, 80.0), 0.15, 10.0)],
        seed=30,
    )
    result = reconstruct(images, config_nomimal)
    zones = detect_bumps(result.courbure, result.qualite, config_nomimal)
    assert zones == [] or all(z.score < 0.5 for z in zones)
    assert all(not z.confirmee_par_deflectometrie for z in zones)


@pytest.mark.exigence("EXG-ECL-026")
def test_oracle_cas_qualite(config_nomimal: DeflectoConfig) -> None:
    """Région saturée NON_EXPLOITABLE ; bosse hors zone toujours détectée."""
    h = w = 200
    # Bosse à gauche, saturation à droite (recouvre une 2ᵉ bosse fantôme)
    images, _ = synthesize_scene(
        h,
        w,
        config_nomimal,
        bumps=[
            ((50.0, 100.0), 0.3, 20.0),
            ((150.0, 100.0), 0.3, 20.0),
        ],
        seed=40,
        saturate_bbox_xywh=(120, 60, 70, 80),
    )
    result = reconstruct(images, config_nomimal)
    sat = result.qualite[60:140, 120:190]
    assert np.all(sat == int(QualitePixel.NON_EXPLOITABLE))

    zones = detect_bumps(result.courbure, result.qualite, config_nomimal)
    assert len(zones) >= 1
    # Aucune détection dont le centre tombe dans la région saturée
    for z in zones:
        ex, ey = _centre(z)
        assert not (120 <= ex < 190 and 60 <= ey < 140)
    # La bosse de gauche reste vue
    assert any(abs(_centre(z)[0] - 50.0) <= 8 for z in zones)


@pytest.mark.exigence("EXG-ECL-025")
def test_oracle_invariance_positions(config_nomimal: DeflectoConfig) -> None:
    """Même bosse en 4 positions → 4 détections cohérentes."""
    h = w = 220
    positions = [(55.0, 55.0), (165.0, 55.0), (55.0, 165.0), (165.0, 165.0)]
    profondeurs = []
    for i, (cx, cy) in enumerate(positions):
        images, _ = synthesize_scene(
            h,
            w,
            config_nomimal,
            bumps=[((cx, cy), 0.3, 20.0)],
            seed=50 + i,
        )
        result = reconstruct(images, config_nomimal)
        zones = detect_bumps(result.courbure, result.qualite, config_nomimal)
        assert len(zones) == 1, f"position {cx},{cy} → {len(zones)} zones"
        ex, ey = _centre(zones[0])
        assert abs(ex - cx) <= 5.0
        assert abs(ey - cy) <= 5.0
        profondeurs.append(zones[0].profondeur_estimee_mm)
        assert zones[0].confirmee_par_deflectometrie is True
    # Cohérence : profondeurs dans une fourchette relative de 25 %
    mean_p = float(np.mean(profondeurs))
    assert all(abs(p - mean_p) / mean_p <= 0.25 for p in profondeurs)

"""Fixtures partagées — géométrie de test reproductible."""

from __future__ import annotations

import pytest

from deflectometry import DeflectoConfig


@pytest.fixture
def config_nomimal() -> DeflectoConfig:
    """Config typique : GSD 0,5 mm/px, période 30 mm ≤ 40."""
    return DeflectoConfig(
        gsd_mm_px=0.5,
        periode_motif_mm=30.0,
        distance_panneau_surface_mm=400.0,
        distance_camera_surface_mm=600.0,
        seuil_modulation=0.05,
        fraction_seuil_courbure=0.30,
        nms_min_distance_px=8,
    )

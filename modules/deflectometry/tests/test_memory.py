"""EXG-CYC-013 — résolution binnée 4096×3072, budget mémoire < 2 Go."""

from __future__ import annotations

import sys

import numpy as np
import pytest

from deflectometry import DeflectoConfig, detect_bumps, reconstruct
from tests.synth import images_from_slopes

_TWO_GIB = 2 * (1024**3)


def _peak_rss_bytes() -> int | None:
    """RSS pic process si disponible (Linux CI) ; None sinon."""
    try:
        import resource

        # ru_maxrss : Ko sous Linux, octets sous macOS — normalise en octets
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            return int(rss)
        return int(rss) * 1024
    except Exception:
        return None


@pytest.mark.exigence("EXG-CYC-013")
def test_resolution_binnee_budget_memoire() -> None:
    """reconstruct + detect_bumps sur 4096×3072 dans le budget worker < 2 Go."""
    config = DeflectoConfig(
        gsd_mm_px=0.5,
        periode_motif_mm=30.0,
        distance_panneau_surface_mm=400.0,
        distance_camera_surface_mm=600.0,
    )
    h, w = 3072, 4096
    s_x = np.zeros((h, w), dtype=np.float32)
    s_y = np.zeros((h, w), dtype=np.float32)

    images = images_from_slopes(s_x, s_y, config)
    del s_x, s_y
    assert images.shape == (8, h, w)
    assert images.dtype == np.float32

    result = reconstruct(images, config)
    del images
    assert result.courbure.dtype == np.float32
    assert result.courbure.shape == (h, w)

    zones = detect_bumps(result.courbure, result.qualite, config)
    assert isinstance(zones, list)

    peak = _peak_rss_bytes()
    if peak is not None:
        assert peak < _TWO_GIB, f"RSS pic {peak / 1e9:.2f} Go ≥ 2 Go"

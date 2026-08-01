"""EXG-ECL-021 — reconstruction de phase 4-buckets sur signal connu."""

from __future__ import annotations

import numpy as np
import pytest

from deflectometry.phase import phase_4buckets, validate_index_phase
from deflectometry.types import INDEX_PHASE_MAX, INDEX_PHASE_MIN, Modalite


@pytest.mark.exigence("EXG-ECL-021")
def test_phase_4buckets_signal_connu() -> None:
    """φ connue → I_k = A + B cos(φ + kπ/2) → phase reconstruite à ε près."""
    phi = np.array(
        [[0.0, np.pi / 4], [np.pi / 2, -np.pi / 3]], dtype=np.float64
    )
    a, b = 0.5, 0.4
    frames = [
        a + b * np.cos(phi + k * np.pi / 2.0) for k in range(4)
    ]
    phase, mod = phase_4buckets(*frames)
    # atan2 renvoie (−π, π] : comparer via différence angulaire
    err = np.arctan2(np.sin(phase - phi), np.cos(phase - phi))
    assert np.max(np.abs(err)) < 1e-5
    assert np.allclose(mod, b, atol=1e-5)


@pytest.mark.exigence("EXG-ECL-021")
def test_index_phase_contrat() -> None:
    for i in range(INDEX_PHASE_MIN, INDEX_PHASE_MAX + 1):
        validate_index_phase(i)
    with pytest.raises(ValueError):
        validate_index_phase(4)
    with pytest.raises(ValueError):
        validate_index_phase(-1)


@pytest.mark.exigence("EXG-ECL-021")
def test_modalite_structuree_contrat() -> None:
    assert Modalite.STRUCTUREE_H.value == "STRUCTUREE_H"
    assert Modalite.STRUCTUREE_V.value == "STRUCTUREE_V"

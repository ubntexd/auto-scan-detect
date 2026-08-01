"""Algorithme 4-buckets (décalage de phase) — EXG-ECL-021."""

from __future__ import annotations

import numpy as np


def phase_4buckets(
    i0: np.ndarray,
    i1: np.ndarray,
    i2: np.ndarray,
    i3: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Reconstruit phase et modulation à partir de 4 images déphasées de π/2.

    Modèle : I_k = A + B · cos(φ + k·π/2), k ∈ {0,1,2,3}.

    Returns
    -------
    phase : ndarray
        φ = atan2(I3 − I1, I0 − I2), radians ∈ (−π, π].
    modulation : ndarray
        Amplitude B = ½ · √((I3−I1)² + (I0−I2)²).
    """
    d31 = np.subtract(i3, i1, dtype=np.float32)
    d02 = np.subtract(i0, i2, dtype=np.float32)
    phase = np.atan2(d31, d02).astype(np.float32, copy=False)
    modulation = (0.5 * np.sqrt(d31 * d31 + d02 * d02)).astype(np.float32, copy=False)
    return phase, modulation


def validate_index_phase(index_phase: int) -> None:
    """Contrôle index_phase ∈ [0, 3] (image.schema.json)."""
    if not isinstance(index_phase, (int, np.integer)) or isinstance(
        index_phase, bool
    ):
        raise TypeError(f"index_phase doit être un entier, reçu {type(index_phase)}")
    if index_phase < 0 or index_phase > 3:
        raise ValueError(f"index_phase={index_phase} hors de [0, 3]")

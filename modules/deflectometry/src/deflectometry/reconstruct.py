"""Chaîne phase → pente → courbure + carte de qualité (EXG-ECL-021..026)."""

from __future__ import annotations

import numpy as np

from deflectometry.config import DeflectoConfig
from deflectometry.phase import phase_4buckets
from deflectometry.types import DeflectoResult, QualitePixel


def _unwrap2d(phase: np.ndarray) -> np.ndarray:
    """Déroulement 2D approximatif (lignes puis colonnes)."""
    out = np.unwrap(np.asarray(phase, dtype=np.float64), axis=1)
    out = np.unwrap(out, axis=0)
    return out.astype(np.float32, copy=False)


def _wrapped_grad_per_mm(
    phase: np.ndarray, gsd_mm_px: float
) -> tuple[np.ndarray, np.ndarray]:
    """∇φ [rad/mm] robuste au wrapping via différence angulaire."""
    p = np.asarray(phase, dtype=np.float32)
    ddx = np.angle(np.exp(1j * (np.roll(p, -1, axis=1) - p))).astype(np.float32)
    ddy = np.angle(np.exp(1j * (np.roll(p, -1, axis=0) - p))).astype(np.float32)
    # Différences arrière sur le dernier index (roll wrap invalid)
    ddx[:, -1] = np.angle(np.exp(1j * (p[:, -1] - p[:, -2]))).astype(np.float32)
    ddy[-1, :] = np.angle(np.exp(1j * (p[-1, :] - p[-2, :]))).astype(np.float32)
    inv = np.float32(1.0 / gsd_mm_px)
    return ddx * inv, ddy * inv


def reconstruct(
    images: np.ndarray,
    config: DeflectoConfig,
) -> DeflectoResult:
    """8 images (H0..H3, V0..V3) → phase, pente, courbure, qualité, modulation.

    Ordre contrat (§21.1) : indices 0–3 = STRUCTUREE_H phases 0–3,
    indices 4–7 = STRUCTUREE_V phases 0–3.
    """
    arr = np.asarray(images)
    if arr.ndim != 3 or arr.shape[0] != 8:
        raise ValueError(
            f"images doit avoir la forme (8, H, W), reçu {getattr(arr, 'shape', None)}"
        )

    h0 = arr[0].astype(np.float32, copy=False)
    h1 = arr[1].astype(np.float32, copy=False)
    h2 = arr[2].astype(np.float32, copy=False)
    h3 = arr[3].astype(np.float32, copy=False)
    phase_h, mod_h = phase_4buckets(h0, h1, h2, h3)
    del h0, h1, h2, h3

    v0 = arr[4].astype(np.float32, copy=False)
    v1 = arr[5].astype(np.float32, copy=False)
    v2 = arr[6].astype(np.float32, copy=False)
    v3 = arr[7].astype(np.float32, copy=False)
    phase_v, mod_v = phase_4buckets(v0, v1, v2, v3)
    del v0, v1, v2, v3

    modulation = np.maximum(mod_h, mod_v)

    qualite = np.where(
        modulation >= config.seuil_modulation,
        np.int8(QualitePixel.EXPLOITABLE),
        np.int8(QualitePixel.NON_EXPLOITABLE),
    )

    s = np.float32(config.sensibilite_phase_par_pente)

    # Pentes via phase déroulée (cartes de sortie)
    phase_h_u = _unwrap2d(phase_h)
    phase_v_u = _unwrap2d(phase_v)
    # Retire la moyenne pour rester centré (bosse relative)
    phase_h_u = phase_h_u - np.float32(phase_h_u.mean())
    phase_v_u = phase_v_u - np.float32(phase_v_u.mean())
    pente_x = (phase_h_u / s).astype(np.float32, copy=False)
    pente_y = (phase_v_u / s).astype(np.float32, copy=False)

    # Courbure via gradients de phase robustes au wrapping : κ = (∂φh/∂x + ∂φv/∂y) / S
    dph_dx, _ = _wrapped_grad_per_mm(phase_h, config.gsd_mm_px)
    _, dpv_dy = _wrapped_grad_per_mm(phase_v, config.gsd_mm_px)
    courbure = ((dph_dx + dpv_dy) / s).astype(np.float32, copy=False)

    mask_ne = qualite == QualitePixel.NON_EXPLOITABLE
    if np.any(mask_ne):
        courbure = courbure.copy()
        courbure[mask_ne] = 0.0

    return DeflectoResult(
        phase_h=phase_h,
        phase_v=phase_v,
        pente_x=pente_x,
        pente_y=pente_y,
        courbure=courbure,
        qualite=qualite,
        modulation=modulation,
    )

"""Générateur synthétique déterministe — oracle numérique (aucun binaire).

Modèle optique simplifié (réflexion spéculaire, petits angles)
--------------------------------------------------------------
Surface z(x, y) [mm]. Pentes s_x = ∂z/∂x, s_y = ∂z/∂y (adimensionnelles).

Un rayon caméra se réfléchit sur la surface et intercepte le panneau à une
distance L = ``distance_panneau_surface_mm``. Pour de petits angles, le
déplacement latéral sur le panneau vaut ≈ 2 · L · s (loi de la réflexion).

Le motif sinusoïdal de période p = ``periode_motif_mm`` impose la phase
observée :

    φ = (2π / p) · (u₀ + 2 · L · s)  ⇒  δφ = (4π · L / p) · s

Les intensités 4-buckets :

    I_k = A + B · cos(φ + k · π/2),  k ∈ {0,1,2,3}

Orientation H : φ = S · s_x ; orientation V : φ = S · s_y ;
avec S = sensibilite_phase_par_pente de DeflectoConfig.

Limites documentées dans QUESTIONS.md (pas de distorsion lentille, pas
d'ombrage mutuel, albedo uniforme).
"""

from __future__ import annotations

import numpy as np

from deflectometry.config import DeflectoConfig


def gaussian_bump_z(
    height: int,
    width: int,
    gsd_mm_px: float,
    centre_xy_px: tuple[float, float],
    profondeur_mm: float,
    diametre_mm: float,
) -> np.ndarray:
    """Surface z [mm] : plan + bosse gaussienne (diamètre := 4σ)."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float64)
    cx, cy = centre_xy_px
    sigma_mm = diametre_mm / 4.0
    sigma_px = sigma_mm / gsd_mm_px
    r2 = (xx - cx) ** 2 + (yy - cy) ** 2
    z = profondeur_mm * np.exp(-r2 / (2.0 * sigma_px**2))
    return z.astype(np.float64)


def slopes_from_z(z_mm: np.ndarray, gsd_mm_px: float) -> tuple[np.ndarray, np.ndarray]:
    """Pentes s_x, s_y par gradient spatial (unités mm/mm)."""
    gy, gx = np.gradient(z_mm, gsd_mm_px)
    return gx, gy


def images_from_slopes(
    s_x: np.ndarray,
    s_y: np.ndarray,
    config: DeflectoConfig,
    *,
    albedo: float = 0.5,
    modulation_amp: float = 0.4,
    rng: np.random.Generator | None = None,
    noise_std: float = 0.0,
) -> np.ndarray:
    """Produit le tenseur (8, H, W) float32 — H0..H3 puis V0..V3."""
    s = config.sensibilite_phase_par_pente
    phase_h = (s * s_x).astype(np.float64)
    phase_v = (s * s_y).astype(np.float64)

    def _four(phase: np.ndarray) -> list[np.ndarray]:
        out = []
        for k in range(4):
            img = albedo + modulation_amp * np.cos(phase + k * np.pi / 2.0)
            if rng is not None and noise_std > 0:
                img = img + rng.normal(0.0, noise_std, size=img.shape)
            out.append(np.clip(img, 0.0, 1.0).astype(np.float32))
        return out

    frames = _four(phase_h) + _four(phase_v)
    return np.stack(frames, axis=0)


def synthesize_scene(
    height: int,
    width: int,
    config: DeflectoConfig,
    *,
    bumps: list[tuple[tuple[float, float], float, float]] | None = None,
    seed: int = 0,
    noise_std: float = 0.0,
    saturate_bbox_xywh: tuple[int, int, int, int] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Scène complète → (images[8,H,W], z_mm[H,W]).

    bumps : liste de ((cx, cy), profondeur_mm, diametre_mm).
    saturate_bbox_xywh : région forcée à 1.0 sur les 8 frames (saturation).
    """
    rng = np.random.default_rng(seed)
    z = np.zeros((height, width), dtype=np.float64)
    for (cx, cy), profondeur, diametre in bumps or []:
        z += gaussian_bump_z(
            height, width, config.gsd_mm_px, (cx, cy), profondeur, diametre
        )
    s_x, s_y = slopes_from_z(z, config.gsd_mm_px)
    images = images_from_slopes(
        s_x, s_y, config, rng=rng, noise_std=noise_std
    )
    if saturate_bbox_xywh is not None:
        x, y, bw, bh = saturate_bbox_xywh
        images[:, y : y + bh, x : x + bw] = 1.0
    return images, z

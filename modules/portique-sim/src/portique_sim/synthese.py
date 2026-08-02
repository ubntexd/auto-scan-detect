"""Génération synthétique déterministe des images du passage.

Deux familles :

- images de VUE (uint8, une par vue/modalité) soumises au VRAI module qc ;
- piles de 8 images de phase (float32, ordre contractuel §21.1 : H 0..3
  puis V 0..3) soumises à la VRAIE chaîne deflectometry.

Le modèle optique des images de phase est celui documenté par
``deflectometry.reconstruct`` (réflexion spéculaire au premier ordre :
``phi = (2·pi/T)·(u_plan + 2·d·s)``) — ré-implémenté ICI, dans le module
portique-sim, sans toucher au module voisin. Tout est seedé : deux rejeux
produisent des tableaux strictement identiques.
"""

from __future__ import annotations

import numpy as np

from deflectometry import DeflectoConfig


def image_vue(hauteur: int, largeur: int, seed: int) -> np.ndarray:
    """Image de vue synthétique VALIDE pour le qc par défaut : texture
    contrastée (gradient sinusoïdal + bruit), ni saturée ni noire."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 20.0, largeur)
    base = 120.0 + 60.0 * np.sin(x)[None, :]
    img = base + rng.normal(0.0, 15.0, (hauteur, largeur))
    return np.clip(img, 0.0, 255.0).astype(np.uint8)


def image_degeneree() -> np.ndarray:
    """Vue dégénérée 0×0 (scénario S3) — INVALIDE d'office au qc."""
    return np.zeros((0, 0), dtype=np.uint8)


def surface_plane(hauteur: int, largeur: int) -> np.ndarray:
    """Surface z = 0 (mm)."""
    return np.zeros((hauteur, largeur), dtype=np.float64)


def surface_avec_bosse(
    hauteur: int,
    largeur: int,
    centre_px: tuple[float, float],
    profondeur_mm: float,
    diametre_mm: float,
    gsd_mm_px: float,
) -> np.ndarray:
    """Surface plane + bosse gaussienne (convention diamètre = 6·sigma)."""
    sigma_mm = diametre_mm / 6.0
    cx, cy = centre_px
    x_mm = (np.arange(largeur, dtype=np.float64) - cx) * gsd_mm_px
    y_mm = (np.arange(hauteur, dtype=np.float64) - cy) * gsd_mm_px
    r2 = x_mm[None, :] ** 2 + y_mm[:, None] ** 2
    return profondeur_mm * np.exp(-r2 / (2.0 * sigma_mm * sigma_mm))


def images_deflectometrie(
    surface_z_mm: np.ndarray,
    config: DeflectoConfig,
    bruit: float,
    seed: int,
) -> np.ndarray:
    """Les 8 images de phase (float32, [0, 1]) de la surface donnée.

    Ordre contractuel §21.1 : STRUCTUREE_H phases 0..3 puis STRUCTUREE_V
    phases 0..3 (décalages de pi/2, EXG-ECL-021).
    """
    z = np.asarray(surface_z_mm, dtype=np.float64)
    h, w = z.shape
    gsd = config.gsd_mm_px
    t = config.periode_motif_mm
    d = config.distance_surface_panneau_mm

    s_y, s_x = np.gradient(z, gsd, gsd)
    x_mm = np.arange(w, dtype=np.float64)[None, :] * gsd
    y_mm = np.arange(h, dtype=np.float64)[:, None] * gsd
    phi_h = (2.0 * np.pi / t) * (x_mm + 2.0 * d * s_x)
    phi_v = (2.0 * np.pi / t) * (y_mm + 2.0 * d * s_y)

    rng = np.random.default_rng(seed)
    images = np.empty((8, h, w), dtype=np.float32)
    for k in range(4):
        dephasage = k * np.pi / 2.0
        images[k] = 0.5 + 0.4 * np.cos(phi_h + dephasage)
        images[4 + k] = 0.5 + 0.4 * np.cos(phi_v + dephasage)
    if bruit > 0.0:
        images += rng.normal(0.0, bruit, images.shape).astype(np.float32)
    return np.clip(images, 0.0, 1.0)


def points_recalage(seed: int, bruit_px: float) -> tuple[np.ndarray, np.ndarray]:
    """Points appariés avant/après d'une face : grille 3×3 + translation
    (2, −1,5) px + bruit gaussien d'écart-type ``bruit_px`` (seedé)."""
    p = np.array(
        [[x, y] for x in (50.0, 250.0, 450.0) for y in (40.0, 180.0, 340.0)]
    )
    rng = np.random.default_rng(seed)
    q = p + np.array([2.0, -1.5]) + rng.normal(0.0, bruit_px, p.shape)
    return p, q

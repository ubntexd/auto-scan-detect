"""Générateur synthétique d'images de déflectométrie (oracle numérique).

Modèle de réflexion spéculaire SIMPLIFIÉ (hypothèses documentées) :

1. Le panneau affiche un motif sinusoïdal 1D de période ``periode_motif_mm``
   exprimée en mm sur la surface : horizontal (phase variant le long de
   l'axe x image) pour STRUCTUREE_H, vertical (axe y) pour STRUCTUREE_V.
2. La caméra est quasi-télécentrique et vise la surface à incidence
   normale : le pixel (x, y) observe le point de surface
   (x·gsd, y·gsd) mm, sans distorsion ni perspective.
3. Réflexion spéculaire au premier ordre (petites pentes) : une pente
   locale s = dz/dx décale le point du panneau vu par réflexion de
   ``2·d·s`` mm, avec d = distance surface-panneau. La phase observée est
   donc ``phi_h = (2·pi/T)·(x_mm + 2·d·dz/dx)`` (idem en y pour V).
4. Éclairage/réflectance uniformes : I_k = offset + amplitude·cos(phi +
   k·pi/2), k = index_phase 0..3 (contrat §21.1). Bruit gaussien additif
   d'écart-type ``bruit`` par pixel et par image, intensités bornées [0, 1].
5. La hauteur z du défaut ne déplace pas le pixel d'observation (terme de
   parallaxe négligé devant le terme de pente, licite car z << d).

Le générateur est déterministe (numpy Generator seedé) et ne produit AUCUN
fichier : uniquement des tableaux en mémoire.
"""

from __future__ import annotations

import numpy as np

from deflectometry import DeflectoConfig


def config_test(**surcharges) -> DeflectoConfig:
    """Configuration géométrique de référence des tests.

    Géométrie choisie pour que les différences de phase par pixel restent
    < pi pour les bosses de la table §10 (pas de repliement de la pente,
    donc pas d'aliasing de la courbure).
    """
    defauts = dict(
        gsd_mm_px=0.5,
        periode_motif_mm=20.0,  # <= 40 mm (EXG-ECL-020)
        distance_surface_panneau_mm=50.0,
        distance_surface_camera_mm=1500.0,
    )
    defauts.update(surcharges)
    return DeflectoConfig(**defauts)


def surface_plane(hauteur_px: int, largeur_px: int) -> np.ndarray:
    """Surface z = 0 (mm)."""
    return np.zeros((hauteur_px, largeur_px), dtype=np.float64)


def bosse_gaussienne(
    hauteur_px: int,
    largeur_px: int,
    centre_px: tuple[float, float],
    profondeur_mm: float,
    diametre_mm: float,
    gsd_mm_px: float,
) -> np.ndarray:
    """Surface plane + bosse gaussienne z = h·exp(-r²/(2·sigma²)).

    Convention : diametre = 6·sigma (empreinte à ±3 sigma).
    ``centre_px`` est (cx, cy) en pixels.
    """
    sigma_mm = diametre_mm / 6.0
    cx, cy = centre_px
    x_mm = (np.arange(largeur_px, dtype=np.float64) - cx) * gsd_mm_px
    y_mm = (np.arange(hauteur_px, dtype=np.float64) - cy) * gsd_mm_px
    r2 = x_mm[None, :] ** 2 + y_mm[:, None] ** 2
    return profondeur_mm * np.exp(-r2 / (2.0 * sigma_mm * sigma_mm))


def genere_images(
    surface_z_mm: np.ndarray,
    config: DeflectoConfig,
    amplitude: float = 0.4,
    offset: float = 0.5,
    bruit: float = 0.0,
    seed: int = 0,
    bbox_saturee_px: tuple[int, int, int, int] | None = None,
) -> np.ndarray:
    """Produit les 8 images de phase (ordre contractuel : H 0..3 puis V 0..3).

    Args:
        surface_z_mm: hauteur z(x, y) en mm, forme (H, W).
        config: géométrie (gsd, période du motif, distance panneau).
        amplitude: amplitude de modulation B du motif.
        offset: intensité moyenne A.
        bruit: écart-type du bruit gaussien additif (0 = sans bruit).
        seed: graine du générateur pseudo-aléatoire (déterminisme).
        bbox_saturee_px: (x0, y0, x1, y1) exclusif ; si fourni, la région
            est forcée à 1,0 sur les 8 images (saturation capteur simulée).

    Returns:
        Tableau float32 (8, H, W) d'intensités dans [0, 1].
    """
    z = np.asarray(surface_z_mm, dtype=np.float64)
    h, w = z.shape
    gsd = config.gsd_mm_px
    t = config.periode_motif_mm
    d = config.distance_surface_panneau_mm

    # Pentes dz/dx, dz/dy (mm/mm) par différences centrées.
    s_y, s_x = np.gradient(z, gsd, gsd)

    x_mm = np.arange(w, dtype=np.float64)[None, :] * gsd
    y_mm = np.arange(h, dtype=np.float64)[:, None] * gsd
    phi_h = ((2.0 * np.pi / t) * (x_mm + 2.0 * d * s_x)).astype(np.float32)
    phi_v = ((2.0 * np.pi / t) * (y_mm + 2.0 * d * s_y)).astype(np.float32)
    del s_x, s_y

    rng = np.random.default_rng(seed)
    images = np.empty((8, h, w), dtype=np.float32)
    amp32, off32 = np.float32(amplitude), np.float32(offset)
    for k in range(4):
        dephasage = np.float32(k * np.pi / 2.0)
        images[k] = off32 + amp32 * np.cos(phi_h + dephasage)
        images[4 + k] = off32 + amp32 * np.cos(phi_v + dephasage)
    del phi_h, phi_v
    if bruit > 0.0:
        images += rng.standard_normal(images.shape, dtype=np.float32) * np.float32(
            bruit
        )
    np.clip(images, 0.0, 1.0, out=images)

    if bbox_saturee_px is not None:
        x0, y0, x1, y1 = bbox_saturee_px
        images[:, y0:y1, x0:x1] = 1.0
    return images

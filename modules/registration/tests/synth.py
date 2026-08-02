"""Oracle synthétique seedé du module registration (MISSION §4).

Aucun binaire : tout est généré par numpy avec graine fixe.
Transformation de référence : échelle 1,02, rotation 1,2°,
translation (30 ; −12) px, appliquée à 40 points.
"""

from __future__ import annotations

import math

import numpy as np

from registration import TransformationSimilitude

GRAINE = 20260802
ECHELLE_VRAIE = 1.02
ROTATION_VRAIE_DEG = 1.2
TX_VRAI = 30.0
TY_VRAI = -12.0
N_POINTS = 40

TRANSFORMATION_VRAIE = TransformationSimilitude(
    echelle=ECHELLE_VRAIE,
    rotation_rad=math.radians(ROTATION_VRAIE_DEG),
    tx=TX_VRAI,
    ty=TY_VRAI,
)


def points_avant(rng: np.random.Generator, n: int = N_POINTS) -> np.ndarray:
    """Nuage de points caractéristiques (optiques, poignées, roues...)."""
    return rng.uniform(0.0, 1000.0, size=(n, 2))


def cas_oracle(
    sigma_bruit_px: float = 0.0,
    fraction_aberrants: float = 0.0,
    n: int = N_POINTS,
    graine: int = GRAINE,
) -> tuple[np.ndarray, np.ndarray]:
    """(points_avant, points_apres) : transformation vraie + bruit
    gaussien seedé + éventuels aberrants grossiers injectés."""
    rng = np.random.default_rng(graine)
    avant = points_avant(rng, n)
    apres = TRANSFORMATION_VRAIE.appliquer(avant)
    if sigma_bruit_px > 0.0:
        apres = apres + rng.normal(0.0, sigma_bruit_px, size=apres.shape)
    n_aberrants = int(fraction_aberrants * n)
    if n_aberrants:
        indices = rng.choice(n, size=n_aberrants, replace=False)
        apres[indices] += rng.uniform(80.0, 250.0, size=(n_aberrants, 2)) * (
            rng.integers(0, 2, size=(n_aberrants, 2)) * 2 - 1
        )
    return avant, apres

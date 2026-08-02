"""Générateurs d'images synthétiques seedées pour l'oracle qc (§4).

Aucun binaire commité : tout est généré déterministe (numpy seedé).
"""

from __future__ import annotations

import numpy as np

GRAINE = 20260802


def damier(taille: int = 96, case: int = 8, bas: int = 64, haut: int = 192) -> np.ndarray:
    """Damier net dans une plage médiane (n'active ni saturation ni noir)."""
    y, x = np.mgrid[0:taille, 0:taille]
    return np.where((y // case + x // case) % 2 == 0, haut, bas).astype(np.uint8)


def _convolution_1d(f: np.ndarray, noyau: np.ndarray, axe: int) -> np.ndarray:
    rayon = len(noyau) // 2
    marges = [(0, 0), (0, 0)]
    marges[axe] = (rayon, rayon)
    fp = np.pad(f, marges, mode="reflect")
    sortie = np.zeros_like(f)
    for i, poids in enumerate(noyau):
        tranche: list[slice] = [slice(None), slice(None)]
        tranche[axe] = slice(i, i + f.shape[axe])
        sortie += poids * fp[tuple(tranche)]
    return sortie


def flou_gaussien(image: np.ndarray, sigma: float) -> np.ndarray:
    """Flou gaussien séparable (padding reflect), sortie uint8."""
    if sigma <= 0:
        return image.copy()
    rayon = int(4 * sigma) + 1
    x = np.arange(-rayon, rayon + 1, dtype=np.float64)
    noyau = np.exp(-(x**2) / (2.0 * sigma**2))
    noyau /= noyau.sum()
    f = image.astype(np.float64)
    f = _convolution_1d(f, noyau, axe=0)
    f = _convolution_1d(f, noyau, axe=1)
    return np.clip(np.rint(f), 0, 255).astype(np.uint8)


def image_bruitee(
    graine: int = GRAINE, taille: int = 100, bas: int = 60, haut: int = 200
) -> np.ndarray:
    """Image « parfaite » : bruit uniforme médian, nette, sans pixel extrême."""
    gen = np.random.default_rng(graine)
    return gen.integers(bas, haut, size=(taille, taille)).astype(np.uint8)


def avec_patch_sature(
    image: np.ndarray, nb_pixels: int, valeur: int = 255
) -> np.ndarray:
    """Copie de l'image avec exactement `nb_pixels` pixels mis à `valeur`."""
    sortie = image.copy()
    sortie.flat[:nb_pixels] = valeur
    return sortie


def avec_pixels_noirs(image: np.ndarray, nb_pixels: int, valeur: int = 0) -> np.ndarray:
    """Copie de l'image avec exactement `nb_pixels` pixels mis à `valeur`."""
    sortie = image.copy()
    sortie.flat[:nb_pixels] = valeur
    return sortie

"""deflectometry — chaîne de reconstruction déflectométrique (§16.5).

Bibliothèque pure sur tableaux numpy : 8 images de phase -> phase -> pente
-> courbure -> détection de bosses, avec carte de qualité. Aucune E/S.
"""

from .config import PERIODE_MOTIF_MAX_MM, DeflectoConfig
from .detect import detect_bumps
from .reconstruct import reconstruct
from .types import (
    INDEX_IMAGES_H,
    INDEX_IMAGES_V,
    MODALITE_STRUCTUREE_H,
    MODALITE_STRUCTUREE_V,
    NB_IMAGES,
    NB_PHASES,
    BumpZone,
    DeflectoResult,
    QualitePixel,
)

__all__ = [
    "DeflectoConfig",
    "DeflectoResult",
    "BumpZone",
    "QualitePixel",
    "reconstruct",
    "detect_bumps",
    "PERIODE_MOTIF_MAX_MM",
    "MODALITE_STRUCTUREE_H",
    "MODALITE_STRUCTUREE_V",
    "INDEX_IMAGES_H",
    "INDEX_IMAGES_V",
    "NB_IMAGES",
    "NB_PHASES",
]

__version__ = "0.1.0"

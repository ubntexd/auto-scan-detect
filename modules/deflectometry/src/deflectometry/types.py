"""Types alignés sur contracts/ (enums.schema.json, image.schema.json)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum

import numpy as np


class Modalite(str, Enum):
    """Valeurs Modalite du contrat — STRUCTUREE_H/V pour la déflectométrie."""

    DIFFUSE_POLARISEE = "DIFFUSE_POLARISEE"
    RASANTE_GAUCHE = "RASANTE_GAUCHE"
    RASANTE_DROITE = "RASANTE_DROITE"
    STRUCTUREE_H = "STRUCTUREE_H"
    STRUCTUREE_V = "STRUCTUREE_V"
    CONTEXTE = "CONTEXTE"


class QualitePixel(IntEnum):
    """Masque de qualité pixel (EXG-ECL-026)."""

    NON_EXPLOITABLE = 0
    EXPLOITABLE = 1


# index_phase contrat image.schema.json : entier 0–3
INDEX_PHASE_MIN = 0
INDEX_PHASE_MAX = 3


@dataclass(frozen=True)
class DeflectoResult:
    """Sortie de reconstruct — cartes phase, pente, courbure, qualité, modulation."""

    phase_h: np.ndarray
    phase_v: np.ndarray
    pente_x: np.ndarray
    pente_y: np.ndarray
    courbure: np.ndarray
    qualite: np.ndarray
    modulation: np.ndarray


@dataclass(frozen=True)
class BumpZone:
    """Zone de bosse détectée sur la courbure (EXG-ECL-023, EXG-GEN-010, EXG-IA-017)."""

    bbox_px: tuple[int, int, int, int]  # x, y, w, h
    profondeur_estimee_mm: float
    diametre_estime_mm: float
    score: float
    confirmee_par_deflectometrie: bool

"""Types du module deflectometry.

Aligné sur ``contracts/schemas/enums.schema.json`` et
``contracts/schemas/image.schema.json`` (lecture seule) :

- les modalités utilisées ici sont ``STRUCTUREE_H`` et ``STRUCTUREE_V``
  (énumération ``Modalite`` du contrat) ;
- ``index_phase`` vaut 0..3 (décalages de pi/2, EXG-ECL-021) ;
- l'ordre des 8 images en entrée de :func:`deflectometry.reconstruct` est
  le contrat §21.1 : H phases 0..3 puis V phases 0..3.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

import numpy as np

# Valeurs de l'énumération `Modalite` du contrat (autoscan://contracts/enums/1.0.0)
MODALITE_STRUCTUREE_H = "STRUCTUREE_H"
MODALITE_STRUCTUREE_V = "STRUCTUREE_V"

# Ordre contractuel des 8 images (§21.1) : indices 0-3 = H, 4-7 = V.
INDEX_IMAGES_H = slice(0, 4)
INDEX_IMAGES_V = slice(4, 8)
NB_IMAGES = 8
NB_PHASES = 4  # index_phase 0..3 (image.schema.json)


class QualitePixel(IntEnum):
    """Masque de qualité par pixel (EXG-ECL-026)."""

    NON_EXPLOITABLE = 0
    EXPLOITABLE = 1


@dataclass(frozen=True)
class DeflectoResult:
    """Sortie de :func:`deflectometry.reconstruct`.

    Toutes les cartes ont la forme (H, W) de l'image d'entrée.

    Attributes:
        phase_h: phase repliée [-pi, pi] issue des 4 images STRUCTUREE_H.
        phase_v: phase repliée [-pi, pi] issue des 4 images STRUCTUREE_V.
        pente_x: pente locale dz/dx (mm/mm), débarrassée de la porteuse
            (plan ajusté aux moindres carrés sur les pixels exploitables).
        pente_y: pente locale dz/dy (mm/mm), idem.
        courbure: laplacien de la surface d²z/dx² + d²z/dy² (mm^-1),
            calculé par doubles différences de phase repliée (la porteuse
            linéaire s'élimine, aucun dépliement requis). Bord de 1 px à 0.
        qualite: uint8, valeurs de :class:`QualitePixel` (EXG-ECL-026).
        modulation: amplitude de modulation B (pire des deux orientations),
            base du masque de qualité.
    """

    phase_h: np.ndarray
    phase_v: np.ndarray
    pente_x: np.ndarray
    pente_y: np.ndarray
    courbure: np.ndarray
    qualite: np.ndarray
    modulation: np.ndarray


@dataclass(frozen=True)
class BumpZone:
    """Une bosse détectée sur la carte de courbure (EXG-ECL-023).

    Attributes:
        bbox_px: (x_min, y_min, x_max, y_max), bornes inclusives en pixels.
        centre_px: (cx, cy) centroïde pondéré par |courbure| (sous-pixel).
        profondeur_estimee_mm: profondeur (ou hauteur) estimée, toujours >= 0.
        diametre_estime_mm: diamètre estimé (convention D = 6·sigma pour un
            profil gaussien).
        est_creux: True si le défaut est un enfoncement (laplacien positif
            au pic, surface creusée vers l'intérieur), False pour une
            protubérance. ``profondeur_estimee_mm`` reste >= 0 dans les
            deux cas.
        score: confiance dans [0, 1] (EXG-GEN-010). Vaut 0,5 exactement pour
            une bosse à la profondeur seuil ``profondeur_min_mm``.
        confirmee_par_deflectometrie: True si score >= seuil_confirmation.
            Seul ce module peut poser ce drapeau (EXG-IA-017).
    """

    bbox_px: tuple[int, int, int, int]
    centre_px: tuple[float, float]
    profondeur_estimee_mm: float
    diametre_estime_mm: float
    est_creux: bool
    score: float
    confirmee_par_deflectometrie: bool

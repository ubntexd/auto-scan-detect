"""Configuration géométrique et seuils — aucune constante magique hors de ce module."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class DeflectoConfig:
    """Géométrie panneau/surface/caméra + seuils de qualité et de détection.

    Toute conversion px→mm et phase→pente dérive de ces champs (contrat §2).
    ``periode_motif_mm`` doit rester ≤ 40 (EXG-ECL-020).
    """

    gsd_mm_px: float
    periode_motif_mm: float
    distance_panneau_surface_mm: float
    distance_camera_surface_mm: float

    # EXG-ECL-026 — défaut provisoire, à caler en TP-02/TP-04
    seuil_modulation: float = 0.05

    # Seuils de détection (table §10 : référence 20 mm / 0,3 mm)
    diametre_ref_mm: float = 20.0
    profondeur_ref_mm: float = 0.3
    # Fraction du pic de courbure attendu pour la bosse de référence
    fraction_seuil_courbure: float = 0.35
    # Demi-largeur de recherche autour d'un pic (en multiples de σ_ref)
    fenetre_mesure_sigma: float = 3.0
    # Distance minimale entre pics (px) pour NMS
    nms_min_distance_px: int = 5
    # Score minimal pour confirmee_par_deflectometrie (EXG-IA-017)
    score_confirmation: float = 0.5

    def __post_init__(self) -> None:
        if self.periode_motif_mm > 40.0:
            raise ValueError(
                f"periode_motif_mm={self.periode_motif_mm} > 40 (EXG-ECL-020)"
            )
        if self.gsd_mm_px <= 0:
            raise ValueError("gsd_mm_px doit être > 0")
        if self.distance_panneau_surface_mm <= 0:
            raise ValueError("distance_panneau_surface_mm doit être > 0")
        if self.distance_camera_surface_mm <= 0:
            raise ValueError("distance_camera_surface_mm doit être > 0")

    @property
    def sensibilite_phase_par_pente(self) -> float:
        """δφ [rad] = S · s, avec S = 4π · L_panneau / p (modèle §QUESTIONS.md)."""
        return (
            4.0
            * math.pi
            * self.distance_panneau_surface_mm
            / self.periode_motif_mm
        )

    @property
    def sigma_ref_mm(self) -> float:
        """σ d'une bosse gaussienne de diamètre ``diametre_ref_mm`` (diamètre = 4σ)."""
        return self.diametre_ref_mm / 4.0

    @property
    def seuil_courbure_abs(self) -> float:
        """Seuil |κ| dérivé de la bosse de référence (κ_pic = 2 A / σ²)."""
        kappa_ref = 2.0 * self.profondeur_ref_mm / (self.sigma_ref_mm**2)
        return self.fraction_seuil_courbure * kappa_ref

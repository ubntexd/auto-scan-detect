"""Configuration du module deflectometry.

Toute valeur géométrique ou seuil vient d'ici — aucune constante magique
dans le code de traitement. Les seuils marqués « provisoire » seront calés
en TP-02/TP-04 (cf. MISSION §2).
"""

from __future__ import annotations

from dataclasses import dataclass, field

PERIODE_MOTIF_MAX_MM = 40.0  # EXG-ECL-020 : période du motif <= 40 mm


@dataclass(frozen=True)
class DeflectoConfig:
    """Paramètres géométriques et de détection.

    Géométrie (conversion px -> mm, modèle optique §16.5) :
        gsd_mm_px: taille sol d'un pixel (mm/px), issue de l'étalonnage.
        periode_motif_mm: période spatiale du motif sinusoïdal affiché sur
            le panneau, exprimée en mm SUR LA SURFACE inspectée (<= 40 mm,
            EXG-ECL-020).
        distance_surface_panneau_mm: distance surface -> panneau lumineux.
            Sensibilité déflectométrique : un défaut de pente s décale le
            point du panneau vu par réflexion de ~ 2·d·s.
        distance_surface_camera_mm: distance surface -> caméra (documentaire
            pour le modèle simplifié : caméra supposée quasi-télécentrique).

    Qualité (EXG-ECL-026) :
        seuil_modulation: amplitude de modulation minimale pour qu'un pixel
            soit EXPLOITABLE (intensités normalisées [0, 1]). Provisoire.
        seuil_saturation: intensité moyenne au-delà de laquelle le pixel est
            considéré saturé -> NON_EXPLOITABLE. Provisoire.
        marge_qualite_px: dilatation (Chebyshev) du masque NON_EXPLOITABLE
            avant détection, pour couvrir la portée des différences finies
            et du lissage.

    Détection (EXG-ECL-023/025) :
        profondeur_min_mm: profondeur de bosse au seuil de sensibilité
            (table §10 du CDC ; provisoire). Le score vaut 0,5 à ce seuil.
        diametre_min_mm: diamètre de bosse au seuil de sensibilité (idem).
        k_sigma_detection: facteur du seuil adaptatif au bruit (seuil =
            k · sigma robuste de la courbure).
        seuil_courbure_mm_inv: plancher absolu du seuil de détection en
            courbure. Si None, dérivé de la bosse seuil :
            profondeur_min_mm / (diametre_min_mm / 6)²  (soit la moitié du
            pic de laplacien de la bosse gaussienne seuil).
        lissage_px: côté de la fenêtre de moyennage de la courbure avant
            détection (impair).
        frac_lobe: fraction du pic de |courbure| délimitant le lobe central
            utilisé pour l'estimation de profondeur.
        aire_min_px: aire minimale (px) d'une composante candidate.
        seuil_confirmation: score minimal pour poser
            ``confirmee_par_deflectometrie`` (EXG-IA-017).
    """

    gsd_mm_px: float
    periode_motif_mm: float
    distance_surface_panneau_mm: float
    distance_surface_camera_mm: float

    seuil_modulation: float = 0.05
    seuil_saturation: float = 0.98
    marge_qualite_px: int = 2

    profondeur_min_mm: float = 0.2
    diametre_min_mm: float = 15.0
    k_sigma_detection: float = 6.0
    seuil_courbure_mm_inv: float | None = None
    lissage_px: int = 3
    frac_lobe: float = 0.1
    aire_min_px: int = 5
    seuil_confirmation: float = 0.5

    def __post_init__(self) -> None:
        if self.gsd_mm_px <= 0:
            raise ValueError("gsd_mm_px doit être > 0")
        if not (0 < self.periode_motif_mm <= PERIODE_MOTIF_MAX_MM):
            raise ValueError(
                f"periode_motif_mm doit être dans ]0, {PERIODE_MOTIF_MAX_MM}] mm "
                "(EXG-ECL-020)"
            )
        if self.distance_surface_panneau_mm <= 0:
            raise ValueError("distance_surface_panneau_mm doit être > 0")
        if self.distance_surface_camera_mm <= 0:
            raise ValueError("distance_surface_camera_mm doit être > 0")
        if self.lissage_px < 1 or self.lissage_px % 2 == 0:
            raise ValueError("lissage_px doit être impair et >= 1")
        if not (0 < self.frac_lobe < 1):
            raise ValueError("frac_lobe doit être dans ]0, 1[")

    @property
    def plancher_courbure_mm_inv(self) -> float:
        """Plancher absolu du seuil de détection (mm^-1)."""
        if self.seuil_courbure_mm_inv is not None:
            return self.seuil_courbure_mm_inv
        sigma_min = self.diametre_min_mm / 6.0
        return self.profondeur_min_mm / (sigma_min * sigma_min)

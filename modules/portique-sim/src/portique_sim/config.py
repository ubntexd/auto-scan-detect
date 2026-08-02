"""Configuration du banc N3 — assemble les configurations VERSIONNÉES des
modules réels (composition root). Aucun seuil voisin n'est redéfini ici :
on instancie leurs objets de configuration publics.

Images réduites 512×384 pour la déflectométrie (oracle MISSION §4 :
durée totale de la suite < 120 s).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from deflectometry import DeflectoConfig
from detect_fuse import ClasseAnomalie, FusionConfig
from orchestrator import PolitiqueDefaillance
from qc import QcConfig
from registration import RecalageConfig

#: Dimensions réduites des images synthétiques (MISSION §4).
HAUTEUR_PX = 384
LARGEUR_PX = 512

#: Les cinq faces couvertes (EXG-GEN-005) — vues obligatoires du dossier.
VUES_OBLIGATOIRES = (
    "AVANT",
    "ARRIERE",
    "FLANC_GAUCHE",
    "FLANC_DROIT",
    "SURFACES_HAUTES",
)


def _deflecto_defaut() -> DeflectoConfig:
    """Géométrie de référence (identique à celle des tests deflectometry) :
    différences de phase par pixel < pi pour les bosses de la table §10."""
    return DeflectoConfig(
        gsd_mm_px=0.5,
        periode_motif_mm=20.0,
        distance_surface_panneau_mm=50.0,
        distance_surface_camera_mm=1500.0,
    )


def _fusion_defaut() -> FusionConfig:
    return FusionConfig(
        iou_groupe=0.1,
        plafond_mono=0.9,
        seuil_rayure_fine_mm=30.0,
        table_detectabilite={
            ClasseAnomalie.BOSSE: 10.0,
            ClasseAnomalie.SALISSURE_LOCALISEE: 5.0,
            ClasseAnomalie.RAYURE: 0.2,
        },
        seuil_confiance=0.5,
    )


@dataclass(frozen=True)
class SimConfig:
    """Photographie de TOUTES les configurations du passage simulé."""

    qc: QcConfig = field(default_factory=QcConfig)
    deflecto: DeflectoConfig = field(default_factory=_deflecto_defaut)
    fusion: FusionConfig = field(default_factory=_fusion_defaut)
    recalage: RecalageConfig = field(default_factory=RecalageConfig)
    politique: PolitiqueDefaillance = PolitiqueDefaillance.BLOCK
    hauteur_px: int = HAUTEUR_PX
    largeur_px: int = LARGEUR_PX
    #: Écart-type du bruit ajouté aux 8 images de déflectométrie.
    bruit_images: float = 0.01
    #: Bruit nominal (px) des points de recalage des faces saines.
    bruit_recalage_nominal_px: float = 0.3


def config_defaut() -> SimConfig:
    """Configuration de référence du banc."""
    return SimConfig()

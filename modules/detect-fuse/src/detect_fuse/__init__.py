"""detect-fuse — fusion multimodale des détections (§26.3), module pur stdlib."""

from detect_fuse.config import FusionConfig
from detect_fuse.enums import (
    CLASSES_DE_REJET,
    MODALITES_STRUCTUREES,
    ClasseAnomalie,
    FaceVehicule,
    Modalite,
    StatutAnomalie,
)
from detect_fuse.fusion import fusionner
from detect_fuse.modeles import AnomalieFusionnee, Bbox, Detection, ResultatFusion

__all__ = [
    "AnomalieFusionnee",
    "Bbox",
    "CLASSES_DE_REJET",
    "ClasseAnomalie",
    "Detection",
    "FaceVehicule",
    "FusionConfig",
    "MODALITES_STRUCTUREES",
    "Modalite",
    "ResultatFusion",
    "StatutAnomalie",
    "fusionner",
]

__version__ = "1.0.0"

"""lighting-gateway — interface `LightingController` + fake (vague 4).

Périmètre : interface + fake + suite de contrat ; matériel réel en P1.
"""

from .etats import (
    EtatPanneau,
    EtatPanneaux,
    PatternConfirmed,
    PatternFault,
)
from .fake import LATENCE_NOMINALE_MS, FakeLightingController
from .interface import LightingController
from .motifs import (
    MODALITES_STRUCTUREES,
    NB_PHASES,
    ORIENTATION_PAR_MODALITE,
    PANNEAUX_PAR_MODALITE,
    PERIODE_MAX_MM,
    Modalite,
    Orientation,
    Panneau,
    Pattern,
    diffuse,
    rasante_droite,
    rasante_gauche,
    sequence_balayage,
    structuree,
)

__all__ = [
    "EtatPanneau",
    "EtatPanneaux",
    "FakeLightingController",
    "LATENCE_NOMINALE_MS",
    "LightingController",
    "MODALITES_STRUCTUREES",
    "Modalite",
    "NB_PHASES",
    "ORIENTATION_PAR_MODALITE",
    "Orientation",
    "PANNEAUX_PAR_MODALITE",
    "PERIODE_MAX_MM",
    "Panneau",
    "Pattern",
    "PatternConfirmed",
    "PatternFault",
    "diffuse",
    "rasante_droite",
    "rasante_gauche",
    "sequence_balayage",
    "structuree",
]

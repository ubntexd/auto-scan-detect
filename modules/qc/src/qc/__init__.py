"""qc — contrôle qualité des images AUTO-SCAN DETECT (§24).

Fonctions pures numpy exécutées AVANT toute analyse IA (EXG-QLT-001,
EXG-GEN-007). Aucune E/S fichier, aucun seuil en dur (tout dans QcConfig).
"""

from .api import controler_sequence, controler_vue, statut_dossier
from .config import QcConfig
from .statuts import SEVERITE, StatutVue, pire_statut
from .types import MetaVue, ResultatQc, ResultatSequence, StatutDossier

__all__ = [
    "SEVERITE",
    "MetaVue",
    "QcConfig",
    "ResultatQc",
    "ResultatSequence",
    "StatutDossier",
    "StatutVue",
    "controler_sequence",
    "controler_vue",
    "pire_statut",
    "statut_dossier",
]

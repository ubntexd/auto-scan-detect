"""orchestrator — machine à états §20 du CDC AUTO-SCAN DETECT (bibliothèque pure).

Aucune E/S, aucun réseau, aucun disque, aucune horloge : les gardes (horloge,
compteurs d'essais, politique de site) sont évaluées par l'appelant et
passées en paramètre. Les actions retournées ne sont jamais exécutées ici.
"""

from . import actions
from .enums import EtatDossier, EtatPortique, Evenement, PolitiqueDefaillance
from .erreurs import AnomalieLogicielle, TransitionInterdite
from .gardes import Gardes, conditions_lavage_reunies
from .machine import (
    DossierMachine,
    Ligne,
    PAIRES_LEGALES_DOSSIER,
    PAIRES_LEGALES_PORTIQUE,
    PortiqueMachine,
    Transition,
    step_dossier,
    step_portique,
)

__all__ = [
    "actions",
    "AnomalieLogicielle",
    "DossierMachine",
    "EtatDossier",
    "EtatPortique",
    "Evenement",
    "Gardes",
    "Ligne",
    "PAIRES_LEGALES_DOSSIER",
    "PAIRES_LEGALES_PORTIQUE",
    "PolitiqueDefaillance",
    "PortiqueMachine",
    "Transition",
    "TransitionInterdite",
    "conditions_lavage_reunies",
    "step_dossier",
    "step_portique",
]

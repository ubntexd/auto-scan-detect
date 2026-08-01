"""Structures de transition et journal (EXG-CYC-001 / 002)."""

from dataclasses import dataclass

from orchestrator.actions import Action
from orchestrator.enums import EtatDossier, EtatPortique
from orchestrator.events import Evenement


@dataclass(frozen=True)
class AnomalieLogicielle:
    """Enregistrement d'anomalie logicielle — structure retournée, jamais loguée ici."""

    code: str
    etat: str
    evenement: str
    message: str


@dataclass(frozen=True)
class EnregistrementJournal:
    """EXG-CYC-002 — (état, événement, horodatage fourni par l'appelant)."""

    etat: EtatPortique | EtatDossier
    evenement: Evenement
    horodatage: str


@dataclass(frozen=True)
class Transition:
    etat_suivant: EtatPortique | EtatDossier
    actions: tuple[Action, ...]
    journal: EnregistrementJournal

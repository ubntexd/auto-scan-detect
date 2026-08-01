"""Anomalies logicielles (EXG-CYC-001).

Toute transition hors matrice lève `TransitionInterdite` ET porte un
enregistrement d'anomalie logicielle — structure retournée à l'appelant,
jamais loguée par ce module (aucune E/S).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AnomalieLogicielle:
    """Enregistrement journalisable par l'appelant."""

    code: str
    automate: str  # "PORTIQUE" | "DOSSIER"
    etat: str
    evenement: str
    horodatage: str
    detail: str


class TransitionInterdite(Exception):
    """EXG-CYC-001 — couple (état, événement, gardes) hors matrice §20.2."""

    def __init__(self, anomalie: AnomalieLogicielle) -> None:
        super().__init__(
            f"Transition interdite [{anomalie.automate}] "
            f"{anomalie.etat} --{anomalie.evenement}--> ? ({anomalie.detail})"
        )
        self.anomalie = anomalie

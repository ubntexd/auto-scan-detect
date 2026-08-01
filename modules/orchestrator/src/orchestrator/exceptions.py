"""Exceptions de transition."""

from orchestrator.models import AnomalieLogicielle


class TransitionInterdite(Exception):
    """EXG-CYC-001 — transition hors matrice + anomalie logicielle attachée."""

    def __init__(self, anomalie: AnomalieLogicielle) -> None:
        self.anomalie = anomalie
        super().__init__(anomalie.message)

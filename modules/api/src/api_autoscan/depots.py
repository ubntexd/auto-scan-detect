"""Dépôts EN MÉMOIRE injectables.

Le vrai stockage viendra de storage-integrity/BDD en P3 ; l'API v1 ne
connaît que cette interface minimale (ajouter/obtenir/lister).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


class DepotMemoire:
    """Dépôt clé -> élément (dict portant obligatoirement un champ `id`)."""

    def __init__(self, initial: Iterable[dict] | None = None) -> None:
        self._elements: dict[str, dict] = {}
        for element in initial or []:
            self.ajouter(element)

    def ajouter(self, element: dict) -> dict:
        self._elements[element["id"]] = element
        return element

    def obtenir(self, identifiant: str) -> dict | None:
        return self._elements.get(identifiant)

    def lister(self) -> list[dict]:
        return list(self._elements.values())

    def __len__(self) -> int:
        return len(self._elements)


@dataclass
class Depots:
    """Ensemble des dépôts injectés dans `creer_app`."""

    passages: DepotMemoire = field(default_factory=DepotMemoire)
    scans: DepotMemoire = field(default_factory=DepotMemoire)
    inspections: DepotMemoire = field(default_factory=DepotMemoire)
    anomalies: DepotMemoire = field(default_factory=DepotMemoire)
    devices: DepotMemoire = field(default_factory=DepotMemoire)
    avis_lavage: DepotMemoire = field(default_factory=DepotMemoire)
    etat_portique: str = "READY"

"""Journal des appels en mémoire, consultable (EXG-API-013)."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class EntreeJournal:
    """Un appel : appelant, ressource, action, résultat, horodatage."""

    appelant: str
    ressource: str
    action: str
    resultat: int
    horodatage: str

    def en_dict(self) -> dict:
        return asdict(self)


class JournalAppels:
    """Journal additif en mémoire ; la consultation rend des copies."""

    def __init__(self) -> None:
        self._entrees: list[EntreeJournal] = []

    def consigner(self, entree: EntreeJournal) -> None:
        self._entrees.append(entree)

    def entrees(self) -> tuple[EntreeJournal, ...]:
        return tuple(self._entrees)

    def __len__(self) -> int:
        return len(self._entrees)

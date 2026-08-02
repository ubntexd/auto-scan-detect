"""`FluxImage` — flux de transfert d'un fichier image par chunks.

Itérable de chunks ``bytes`` + ``sha256_terminal`` (empreinte annoncée
par le terminal, revérifiée côté serveur — EXG-INF-017). Le flux part
de ``offset_depart`` (reprise exacte après interruption, EXG-DEV-054 /
EXG-INF-016) et suit ``offset`` octet par octet.

Une interruption injectée coupe le flux à un offset EXACT : le chunk
en cours est tronqué à l'octet près, puis ``PullInterrompu`` est levé.
"""

from __future__ import annotations

from typing import Callable, Iterator

from .erreurs import PullInterrompu


class FluxImage:
    """Flux d'un `pull`. Itérer dessus livre les chunks ; ``offset``
    est l'offset absolu du prochain octet à livrer."""

    def __init__(
        self,
        image_id: str,
        donnees: bytes,
        sha256_terminal: str,
        *,
        offset_depart: int = 0,
        taille_chunk: int = 65536,
        interruption_a: int | None = None,
        on_interruption: Callable[[int], None] | None = None,
        on_fin: Callable[[], None] | None = None,
    ) -> None:
        if taille_chunk <= 0:
            raise ValueError("taille_chunk doit être > 0")
        if not 0 <= offset_depart <= len(donnees):
            raise ValueError("offset_depart hors du fichier")
        if interruption_a is not None and interruption_a < offset_depart:
            raise ValueError(
                "interruption_a doit être ≥ offset_depart (déjà livré)"
            )
        self.image_id = image_id
        self.sha256_terminal = sha256_terminal
        self.offset = offset_depart
        self.taille_octets = len(donnees)
        self._donnees = donnees
        self._taille_chunk = taille_chunk
        self._interruption_a = interruption_a
        self._on_interruption = on_interruption
        self._on_fin = on_fin

    def __iter__(self) -> Iterator[bytes]:
        while self.offset < self.taille_octets:
            fin = min(self.offset + self._taille_chunk, self.taille_octets)
            if self._interruption_a is not None and fin > self._interruption_a:
                # Coupure à l'offset EXACT demandé : chunk tronqué.
                fin = self._interruption_a
                if fin > self.offset:
                    chunk = self._donnees[self.offset : fin]
                    self.offset = fin
                    yield chunk
                if self._on_interruption is not None:
                    self._on_interruption(self.offset)
                raise PullInterrompu(self.image_id, self.offset)
            chunk = self._donnees[self.offset : fin]
            self.offset = fin
            yield chunk
        if self._on_fin is not None:
            self._on_fin()

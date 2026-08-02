"""Interface `LightingController` — contrat v1.0.0
(`contracts/interfaces/lighting-controller.md`).

Règle cardinale : AUCUNE acquisition en boucle ouverte. `set_pattern`
ne rend `PatternConfirmed` qu'après confirmation de l'état effectif du
motif, stabilisation comprise (EXG-DEV-022, EXG-ECL-004) ; commutation
≤ 50 ms (EXG-ECL-003). En cas d'échec ou de panneau en défaut :
`PatternFault` (avec modalités indisponibles, §25) — JAMAIS de
confirmation silencieusement fausse.

`status` remonte, par panneau : état, autodiagnostic (LED
défaillantes) et compteur d'heures logique (EXG-ECL-007).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .etats import EtatPanneaux, PatternConfirmed
from .motifs import Pattern


@runtime_checkable
class LightingController(Protocol):
    """Contrat de pilotage de l'éclairage multimodal (§16)."""

    def set_pattern(self, p: Pattern) -> PatternConfirmed:
        """Affiche le motif et ne retourne qu'une fois son état effectif
        confirmé et stabilisé ; lève `PatternFault` sinon."""
        ...

    def status(self) -> EtatPanneaux:
        """État des panneaux : défauts, LED défaillantes, compteurs
        d'heures logiques (EXG-ECL-007)."""
        ...

"""Interface `SiteIO` — contrat v1.0.0 (`contracts/interfaces/site-io.md`).

Capteurs, barrière, afficheur, feu (EXG-CAP-*). Les capteurs de scan ne
sont PAS des dispositifs de sécurité (EXG-CAP-010) ; l'arrêt d'urgence
est câblé hors logiciel (EXG-SEC-002) : cette interface ne fait que
REMONTER son état (événement ``EmergencyStopActive``), jamais le
commander, l'acquitter ni le neutraliser (EXG-GEN-014).

Surface volontairement minimale :

- ``evenements()`` : événements délivrés jusqu'à l'horloge courante ;
- ``display(message)`` : messages EXG-CAP-015 (texte + pictogramme,
  jamais couleur seule — EXG-CAP-016) ;
- ``barrier_request(action)`` : transite par l'automate, jamais
  d'actionnement direct (EXG-CAP-021) ;
- ``beep()`` : signal sonore bref de fin d'acquisition (EXG-CAP-017).
"""

from __future__ import annotations

from typing import Iterator, Protocol, runtime_checkable

from .barriere import ActionBarriere, ReponseAutomate
from .evenements import EvenementSite
from .messages import MessageAfficheur


@runtime_checkable
class SiteIO(Protocol):
    """Contrat d'accès aux entrées/sorties du site."""

    def evenements(self) -> Iterator[EvenementSite]:
        """Événements délivrés jusqu'à l'horloge courante, dans l'ordre,
        chacun une seule fois."""
        ...

    def display(self, message: MessageAfficheur) -> None:
        """Affiche un message EXG-CAP-015 (texte + pictogramme)."""
        ...

    def barrier_request(self, action: ActionBarriere) -> ReponseAutomate:
        """Soumet une demande à l'automate ; jamais d'actionnement direct."""
        ...

    def beep(self) -> None:
        """Signal sonore bref (EXG-CAP-017)."""
        ...

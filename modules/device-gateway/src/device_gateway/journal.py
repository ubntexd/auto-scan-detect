"""Journal du fake — entrées gelées, consultables par les tests.

Le fake journalise TOUT : commandes reçues (arm, shoot, pull,
confirme_integrite, telemetry), événements de flux (interruption,
fin de transfert), injections. Deux rejeux identiques d'un même
scénario produisent deux journaux strictement égaux (oracle §3,
déterminisme du journal).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, unique


@unique
class CategorieJournal(Enum):
    COMMANDE = "commande"      # arm / shoot / pull / confirme_integrite / telemetry
    FLUX = "flux"              # interruption, reprise, fin de transfert
    INJECTION = "injection"    # ois, surchauffe, latence, corruption, interruption
    REFUS = "refus"            # arm refusé, shoot refusé, pull rejeté


@dataclass(frozen=True, slots=True)
class EntreeJournal:
    """Une ligne de journal, horodatée en horloge logique.

    ``t_ms``      : horloge logique au moment de l'entrée.
    ``categorie`` : nature de l'entrée.
    ``action``    : nom de la commande, de l'injection ou de l'événement.
    ``detail``    : charge utile gelée (tuple de scalaires) ou None.
    """

    t_ms: int
    categorie: CategorieJournal
    action: str
    detail: tuple | str | None = None

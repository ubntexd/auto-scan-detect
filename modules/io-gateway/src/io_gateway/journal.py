"""Journal du fake — entrées gelées, consultables par les tests.

Le fake journalise TOUT : événements délivrés, événements supprimés par
injection (capteur muet), commandes reçues (display, barrier_request,
beep), injections de défauts. Deux rejeux identiques d'un même scénario
produisent deux journaux strictement égaux (oracle §4.1).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, unique

from .evenements import EvenementSite


@unique
class CategorieJournal(Enum):
    EVENEMENT_DELIVRE = "evenement_delivre"
    EVENEMENT_SUPPRIME = "evenement_supprime"  # capteur muet
    COMMANDE = "commande"
    INJECTION = "injection"


@dataclass(frozen=True, slots=True)
class EntreeJournal:
    """Une ligne de journal, horodatée en horloge logique.

    ``t_ms``     : horloge logique au moment de l'entrée (pour un
                   événement délivré : son horodatage propre).
    ``categorie``: nature de l'entrée.
    ``action``   : nom de la commande ou de l'injection, ou nom de la
                   classe d'événement.
    ``detail``   : charge utile gelée (événement, arguments, réponse…).
    """

    t_ms: int
    categorie: CategorieJournal
    action: str
    detail: "EvenementSite | tuple | str | None" = None

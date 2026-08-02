"""Barrière automatique — types de la commande indirecte (EXG-CAP-021).

La commande de la barrière est assurée par l'AUTOMATE : le logiciel ne
fait qu'émettre une DEMANDE (`barrier_request`), l'automate répond. Il
n'existe aucune méthode d'actionnement direct (ouvrir/fermer/lever/…).
"""

from __future__ import annotations

from enum import Enum, unique


@unique
class ActionBarriere(Enum):
    """Demandes admissibles auprès de l'automate (contrat : open|close)."""

    OPEN = "open"
    CLOSE = "close"


@unique
class ReponseAutomate(Enum):
    """Réponse de l'automate à une demande de barrière."""

    ACCEPTE = "accepte"
    REFUSE = "refuse"
    DEFAUT = "defaut"

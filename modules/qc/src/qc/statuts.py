"""Statuts de vue (enum StatutVue du contrat, EXG-QLT-010) et règle du pire.

Les valeurs sont EXACTEMENT celles de contracts/schemas/enums.schema.json.
Ordre de sévérité (règle de combinaison §24) :
VALIDE < ACCEPTABLE_AVEC_RESERVE < A_REPRENDRE < INVALIDE.
"""

from __future__ import annotations

import enum
from collections.abc import Iterable


class StatutVue(enum.StrEnum):
    VALIDE = "VALIDE"
    ACCEPTABLE_AVEC_RESERVE = "ACCEPTABLE_AVEC_RESERVE"
    INVALIDE = "INVALIDE"
    A_REPRENDRE = "A_REPRENDRE"


#: Sévérité croissante — le statut final d'une vue est le PIRE de ses contrôles.
SEVERITE: dict[StatutVue, int] = {
    StatutVue.VALIDE: 0,
    StatutVue.ACCEPTABLE_AVEC_RESERVE: 1,
    StatutVue.A_REPRENDRE: 2,
    StatutVue.INVALIDE: 3,
}


def pire_statut(statuts: Iterable[StatutVue]) -> StatutVue:
    """Combine des statuts de contrôles : retourne le pire (VALIDE si vide)."""
    pire = StatutVue.VALIDE
    for s in statuts:
        if SEVERITE[s] > SEVERITE[pire]:
            pire = s
    return pire

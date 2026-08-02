"""Lecture des énumérations du contrat (source unique : contracts/schemas).

Aucun module ne redéfinit ses propres types (contracts/README.md) : les
valeurs admissibles sont lues DEPUIS le fichier de contrat, en local,
sans aucun accès réseau (EXG-API-002).
"""

from __future__ import annotations

import json
from pathlib import Path

_RACINE_DEPOT = Path(__file__).resolve().parents[4]
_CHEMIN_ENUMS = _RACINE_DEPOT / "contracts" / "schemas" / "enums.schema.json"


def _charger_enums() -> dict[str, frozenset[str]]:
    donnees = json.loads(_CHEMIN_ENUMS.read_text(encoding="utf-8"))
    return {
        nom: frozenset(defn["enum"]) for nom, defn in donnees["$defs"].items()
    }


_ENUMS = _charger_enums()

TYPES_SCAN: frozenset[str] = _ENUMS["TypeScan"]
STATUTS_ANOMALIE: frozenset[str] = _ENUMS["StatutAnomalie"]
POLITIQUES_DEFAILLANCE: frozenset[str] = _ENUMS["PolitiqueDefaillance"]
ETATS_PORTIQUE: frozenset[str] = _ENUMS["EtatPortique"]
ETATS_DOSSIER: frozenset[str] = _ENUMS["EtatDossier"]

VERSION_CONTRATS: str = (
    (_RACINE_DEPOT / "contracts" / "VERSION").read_text(encoding="utf-8").strip()
)

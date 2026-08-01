"""Le module est pur (aucune E/S) : les énumérations du contrat sont
transcrites dans `orchestrator.enums`. Ce test (côté test, la lecture disque
est permise) vérifie l'égalité STRICTE, ordre compris, avec
contracts/schemas/enums.schema.json."""

from __future__ import annotations

import json
from pathlib import Path

from orchestrator import EtatDossier, EtatPortique, PolitiqueDefaillance

RACINE = Path(__file__).resolve().parents[3]
SCHEMA = RACINE / "contracts" / "schemas" / "enums.schema.json"


def _valeurs_contrat(nom: str) -> list[str]:
    defs = json.loads(SCHEMA.read_text(encoding="utf-8"))["$defs"]
    return defs[nom]["enum"]


def test_etat_portique_identique_au_contrat():
    assert [e.value for e in EtatPortique] == _valeurs_contrat("EtatPortique")


def test_etat_dossier_identique_au_contrat():
    assert [e.value for e in EtatDossier] == _valeurs_contrat("EtatDossier")


def test_politique_defaillance_identique_au_contrat():
    assert [p.value for p in PolitiqueDefaillance] == _valeurs_contrat(
        "PolitiqueDefaillance"
    )

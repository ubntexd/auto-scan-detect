"""Alignement des énumérations locales sur contracts/schemas/enums.schema.json
(source unique, lecture seule)."""

import json
import pathlib

import pytest

from detect_fuse import ClasseAnomalie, FaceVehicule, Modalite, StatutAnomalie

RACINE = pathlib.Path(__file__).resolve().parents[3]
SCHEMA = json.loads(
    (RACINE / "contracts" / "schemas" / "enums.schema.json").read_text(encoding="utf-8")
)["$defs"]

CORRESPONDANCES = [
    ("Modalite", Modalite),
    ("ClasseAnomalie", ClasseAnomalie),
    ("StatutAnomalie", StatutAnomalie),
    ("FaceVehicule", FaceVehicule),
]


@pytest.mark.parametrize("nom, enum_locale", CORRESPONDANCES, ids=[n for n, _ in CORRESPONDANCES])
def test_enums_identiques_au_contrat(nom, enum_locale):
    """Mêmes valeurs, même ordre que le contrat."""
    assert [m.value for m in enum_locale] == SCHEMA[nom]["enum"]

"""Contrat — télémétrie conforme à `contracts/schemas/telemetry.schema.json`
(EXG-DEV-043) ; la surchauffe injectée est visible en télémétrie
(EXG-DEV-044)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

SCHEMA = json.loads(
    (
        Path(__file__).resolve().parents[3]
        / "contracts"
        / "schemas"
        / "telemetry.schema.json"
    ).read_text(encoding="utf-8")
)

TYPES_JSON = {
    "string": str,
    "number": (int, float),
    "boolean": bool,
}


@pytest.mark.exigence("EXG-DEV-043")
def test_telemetrie_porte_tous_les_champs_requis_du_schema(device):
    doc = device.telemetry().as_dict()
    for champ in SCHEMA["required"]:
        assert champ in doc, f"champ requis manquant : {champ}"
    assert set(doc) <= set(SCHEMA["properties"])


@pytest.mark.exigence("EXG-DEV-043")
def test_telemetrie_types_et_bornes_du_schema(device):
    device.advance_to(2_500)
    doc = device.telemetry().as_dict()
    for champ, spec in SCHEMA["properties"].items():
        valeur = doc[champ]
        attendu = TYPES_JSON[spec["type"]]
        assert isinstance(valeur, attendu), f"{champ}: {type(valeur)}"
        if spec["type"] == "number":
            assert not isinstance(valeur, bool)
    assert 0 <= doc["batterie_pct"] <= 100
    # horodatage dérivé de l'horloge logique, format ISO 8601 UTC
    assert doc["horodatage_utc"].endswith("Z")
    assert "T" in doc["horodatage_utc"]


@pytest.mark.exigence("EXG-DEV-044")
def test_la_surchauffe_injectee_est_visible_en_telemetrie(device):
    avant = device.telemetry().temperature_c
    device.injecter_surchauffe(46.5)
    assert device.telemetry().temperature_c == 46.5
    device.retablir_temperature(avant)
    assert device.telemetry().temperature_c == avant

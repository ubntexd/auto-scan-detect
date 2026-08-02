"""Catalogue §35.2 verrouillé en énumération — liste fermée, valeurs exactes."""

from __future__ import annotations

import pytest

from webhooks import TypeEvenementWebhook

CATALOGUE_35_2 = [
    "passage.created",
    "vehicle.identified",
    "before_scan.completed",
    "wash.authorized",
    "wash.rejected",
    "after_scan.completed",
    "analysis.completed",
    "persistent_dirt.detected",
    "possible_damage.detected",
    "report.ready",
    "device.offline",
    "calibration.drift",
    "storage.warning",
    "system.degraded",
]


@pytest.mark.exigence("EXG-RT-010")
def test_catalogue_exactement_les_14_types_du_cdc():
    assert [t.value for t in TypeEvenementWebhook] == CATALOGUE_35_2
    assert len(TypeEvenementWebhook) == 14


@pytest.mark.exigence("EXG-RT-010")
def test_valeur_hors_catalogue_rejetee():
    with pytest.raises(ValueError):
        TypeEvenementWebhook("webhook.failed")  # alerte interne, pas un type §35.2

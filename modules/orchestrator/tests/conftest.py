"""Fixtures communes des tests orchestrator."""

from __future__ import annotations

import pytest

from orchestrator import Gardes

HORODATAGE = "2026-08-01T12:00:00Z"


@pytest.fixture
def gardes_nominales() -> Gardes:
    return Gardes(horodatage=HORODATAGE)

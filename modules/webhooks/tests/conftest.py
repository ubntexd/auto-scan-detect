"""Doublures de test — fake transport scriptable (oracle §3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

import pytest

from webhooks import ConfigWebhooks, Emetteur, Horloge, ReponseLivraison


@dataclass
class AppelTransport:
    """Trace d'un appel au transport, à l'octet près."""

    cible: str
    corps: bytes
    en_tetes: dict[str, str]
    t_ms: int


@dataclass
class FakeTransport:
    """Transport scriptable : échoue les ``echecs_initiaux`` premiers appels.

    ``exceptions_initiales`` fait LEVER une exception sur les N premiers
    appels (avant de compter les échecs) — aucun échec ne doit être perdu.
    """

    horloge: Horloge
    echecs_initiaux: int = 0
    exceptions_initiales: int = 0
    appels: list[AppelTransport] = field(default_factory=list)

    def livrer(
        self, cible: str, corps: bytes, en_tetes: Mapping[str, str]
    ) -> ReponseLivraison:
        self.appels.append(
            AppelTransport(cible, corps, dict(en_tetes), self.horloge.t_ms)
        )
        if self.exceptions_initiales > 0:
            self.exceptions_initiales -= 1
            raise ConnectionError("transport injoignable (scénario scripté)")
        if self.echecs_initiaux > 0:
            self.echecs_initiaux -= 1
            return ReponseLivraison(succes=False, code=503, detail="indisponible")
        return ReponseLivraison(succes=True, code=200, detail="ok")


SECRET = "secret-de-test-§35.2"
CIBLE = "https://client.example/webhooks/autoscan"


def config(base_ms: int = 100, facteur: int = 3, max_tentatives: int = 5) -> ConfigWebhooks:
    return ConfigWebhooks(
        cible=CIBLE,
        secret=SECRET,
        base_ms=base_ms,
        facteur=facteur,
        max_tentatives=max_tentatives,
    )


@pytest.fixture
def horloge() -> Horloge:
    return Horloge()


def emetteur_avec(
    horloge: Horloge,
    echecs_initiaux: int = 0,
    exceptions_initiales: int = 0,
    **kwargs,
) -> tuple[Emetteur, FakeTransport]:
    transport = FakeTransport(
        horloge=horloge,
        echecs_initiaux=echecs_initiaux,
        exceptions_initiales=exceptions_initiales,
    )
    return Emetteur(transport, config(**kwargs), horloge), transport

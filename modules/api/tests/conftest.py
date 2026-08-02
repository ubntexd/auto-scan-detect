"""Fixtures de la suite api_autoscan (TestClient, horloge fixe, clés)."""

from __future__ import annotations

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from api_autoscan import ApiConfig, CleApi, Depots, Role, creer_app


def routes_metier(app) -> set[tuple[str, str]]:
    """Énumère (méthode, chemin complet) des routes métier de l'app.

    Robuste aux deux représentations de FastAPI : `APIRoute` à plat, ou
    routeurs inclus paresseusement (>= 0.141, `effective_route_contexts`).
    """
    resultat: set[tuple[str, str]] = set()
    for route in app.routes:
        if isinstance(route, APIRoute):
            resultat.update((m, route.path) for m in route.methods)
        elif hasattr(route, "effective_route_contexts"):
            for contexte in route.effective_route_contexts():
                resultat.update((m, contexte.path) for m in contexte.methods)
    return resultat

# Clés API de test : une par rôle ANNEXE B simplifié.
CLES = {
    "cle-operateur": CleApi(nom="poste-operateur-1", role=Role.OPERATEUR),
    "cle-controleur": CleApi(nom="controleur-qualite-1", role=Role.CONTROLEUR),
    "cle-admin": CleApi(nom="admin-systeme", role=Role.ADMIN),
    "cle-partenaire": CleApi(nom="rohan-wash", role=Role.PARTENAIRE),
}

EN_TETES = {role: {"X-Api-Key": cle} for cle, role in
            ((c, i.role) for c, i in CLES.items())}

HORODATAGE_FIXE = "2026-08-02T10:00:00+00:00"


class HorlogeFixe:
    """Horloge injectée (EXG-API-013) : valeur déterministe."""

    def __init__(self, valeur: str = HORODATAGE_FIXE) -> None:
        self.valeur = valeur

    def __call__(self) -> str:
        return self.valeur


@pytest.fixture()
def horloge() -> HorlogeFixe:
    return HorlogeFixe()


@pytest.fixture()
def depots() -> Depots:
    return Depots()


@pytest.fixture()
def app(depots: Depots, horloge: HorlogeFixe):
    config = ApiConfig(cles_api=dict(CLES), horloge=horloge)
    return creer_app(depots, config)


@pytest.fixture()
def client(app) -> TestClient:
    return TestClient(app)


def en_tete(role: Role) -> dict[str, str]:
    return dict(EN_TETES[role])


@pytest.fixture()
def operateur() -> dict[str, str]:
    return en_tete(Role.OPERATEUR)


@pytest.fixture()
def controleur() -> dict[str, str]:
    return en_tete(Role.CONTROLEUR)


@pytest.fixture()
def admin() -> dict[str, str]:
    return en_tete(Role.ADMIN)


@pytest.fixture()
def partenaire() -> dict[str, str]:
    return en_tete(Role.PARTENAIRE)


def creer_passage(client: TestClient, entetes: dict, plaque: str | None = "AA123BB") -> dict:
    reponse = client.post(
        "/api/v1/passages", json={"plaque": plaque}, headers=entetes
    )
    assert reponse.status_code == 201, reponse.text
    return reponse.json()

"""EXG-API-001 — API versionnée /api/v1, documentée en OpenAPI, testable."""

from __future__ import annotations

import pytest

from api_autoscan import MATRICE_ACCES

from conftest import routes_metier

exigence = pytest.mark.exigence


@exigence("EXG-API-001")
def test_toutes_les_routes_metier_sont_prefixees_api_v1(app):
    routes = routes_metier(app)
    assert routes, "aucune route métier enregistrée"
    for _methode, chemin in routes:
        assert chemin.startswith("/api/v1/"), chemin


@exigence("EXG-API-001")
def test_openapi_generee_non_vide_et_coherente(client, admin):
    reponse = client.get("/openapi.json")
    assert reponse.status_code == 200
    doc = reponse.json()
    assert doc["openapi"].startswith("3.")
    assert doc["info"]["title"] == "AUTO-SCAN DETECT — API centrale"
    assert doc["paths"], "OpenAPI sans aucun chemin"


@exigence("EXG-API-001")
def test_openapi_expose_exactement_les_chemins_de_la_matrice(client):
    doc = client.get("/openapi.json").json()
    chemins_openapi = {
        (methode.upper(), chemin)
        for chemin, operations in doc["paths"].items()
        for methode in operations
    }
    assert chemins_openapi == set(MATRICE_ACCES)


@exigence("EXG-API-001")
def test_l_app_est_testable_sans_serveur(client, operateur):
    reponse = client.get("/api/v1/system/health", headers=operateur)
    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "OK"

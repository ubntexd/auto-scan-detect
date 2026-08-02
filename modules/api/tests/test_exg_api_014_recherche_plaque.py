"""EXG-API-014 — aucune donnée personnelle en paramètre d'URL.

Les recherches par plaque passent en POST body UNIQUEMENT ; toute clé
sensible en query string est refusée (400), quelle que soit la route.
"""

from __future__ import annotations

import pytest

from api_autoscan import MATRICE_ACCES
from api_autoscan.app import CLES_QUERY_INTERDITES

exigence = pytest.mark.exigence


def _openapi_parametres_query(client) -> list[str]:
    doc = client.get("/openapi.json").json()
    noms = []
    for operations in doc["paths"].values():
        for operation in operations.values():
            for parametre in operation.get("parameters", []):
                if parametre.get("in") == "query":
                    noms.append(parametre["name"].lower())
    return noms


@exigence("EXG-API-014")
def test_plaque_en_query_refusee_400(client, operateur):
    reponse = client.get(
        "/api/v1/passages", params={"plaque": "AA123BB"}, headers=operateur
    )
    assert reponse.status_code == 400
    assert "EXG-API-014" in reponse.json()["detail"]


@exigence("EXG-API-014")
def test_cle_sensible_refusee_quelle_que_soit_la_casse(client, operateur):
    reponse = client.get(
        "/api/v1/passages", params={"PLAQUE": "AA123BB"}, headers=operateur
    )
    assert reponse.status_code == 400


@exigence("EXG-API-014")
@pytest.mark.parametrize("cle", ["telephone", "immatriculation", "nom", "email"])
def test_autres_donnees_personnelles_refusees_en_query(client, operateur, cle):
    reponse = client.get(
        "/api/v1/wash/status", params={cle: "x"}, headers=operateur
    )
    assert reponse.status_code == 400


@exigence("EXG-API-014")
def test_le_refus_precede_l_authentification_du_contenu_sensible(client):
    """Même sans clé API, la plaque en query est refusée (pas de fuite en
    journal d'accès intermédiaire) : 400 prioritaire sur 401."""
    reponse = client.get("/api/v1/passages", params={"plaque": "AA123BB"})
    assert reponse.status_code == 400


@exigence("EXG-API-014")
def test_recherche_par_plaque_en_post_body_nominale(client, operateur):
    from conftest import creer_passage

    creer_passage(client, operateur, plaque="AA123BB")
    creer_passage(client, operateur, plaque="CC456DD")
    reponse = client.post(
        "/api/v1/passages/search", json={"plaque": "CC456DD"}, headers=operateur
    )
    assert reponse.status_code == 200
    (trouve,) = reponse.json()
    assert trouve["identification"]["plaque"] == "CC456DD"


@exigence("EXG-API-014")
def test_recherche_sans_plaque_dans_le_corps_422(client, operateur):
    reponse = client.post("/api/v1/passages/search", json={}, headers=operateur)
    assert reponse.status_code == 422


@exigence("EXG-API-014")
def test_le_partenaire_peut_rechercher_par_plaque_en_body(client, operateur, partenaire):
    from conftest import creer_passage

    creer_passage(client, operateur, plaque="EE789FF")
    reponse = client.post(
        "/api/v1/passages/search", json={"plaque": "EE789FF"}, headers=partenaire
    )
    assert reponse.status_code == 200
    assert len(reponse.json()) == 1


@exigence("EXG-API-014")
def test_aucune_route_ne_declare_de_parametre_query_sensible(client):
    """Introspection OpenAPI : aucun paramètre de query déclaré ne porte un
    nom sensible — la recherche n'existe qu'en POST body."""
    for nom in _openapi_parametres_query(client):
        assert nom not in CLES_QUERY_INTERDITES, nom


@exigence("EXG-API-014")
def test_il_n_existe_aucune_route_get_de_recherche(client):
    assert ("GET", "/api/v1/passages/search") not in MATRICE_ACCES
    assert ("GET", "/api/v1/vehicles/search") not in MATRICE_ACCES


@exigence("EXG-API-014")
def test_un_parametre_query_non_sensible_reste_admis(client, operateur):
    reponse = client.get(
        "/api/v1/passages", params={"limite": "5"}, headers=operateur
    )
    assert reponse.status_code == 200

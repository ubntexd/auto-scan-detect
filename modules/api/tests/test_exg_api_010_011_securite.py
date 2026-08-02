"""EXG-API-010/011 — X-Api-Key obligatoire, rôles au moindre privilège.

La matrice attendue ci-dessous est ÉCRITE À LA MAIN (indépendante de
`securite.MATRICE_ACCES`) : elle fait oracle. 401 systématique sans clé
ou clé inconnue ; 403 systématique pour tout rôle insuffisant.
"""

from __future__ import annotations

import pytest

from api_autoscan import MATRICE_ACCES, Role

from conftest import en_tete, routes_metier

exigence = pytest.mark.exigence

# (méthode, chemin) -> rôles admis. o=operateur, c=controleur, a=admin,
# p=partenaire. Oracle indépendant du code de production.
O, C, A, P = Role.OPERATEUR, Role.CONTROLEUR, Role.ADMIN, Role.PARTENAIRE
TOUS = (O, C, A, P)

MATRICE_ATTENDUE: dict[tuple[str, str], set[Role]] = {
    ("POST", "/api/v1/passages"): {O, C, A},
    ("GET", "/api/v1/passages"): {O, C, A},
    ("GET", "/api/v1/passages/{passage_id}"): {O, C, A},
    ("POST", "/api/v1/passages/{passage_id}/close"): {O, C, A},
    ("POST", "/api/v1/passages/search"): {O, C, A, P},
    ("POST", "/api/v1/scans/start"): {O, C, A},
    ("POST", "/api/v1/scans/{scan_id}/complete"): {O, C, A},
    ("POST", "/api/v1/scans/{scan_id}/retry"): {O, C, A},
    ("GET", "/api/v1/scans/{scan_id}"): {O, C, A},
    ("GET", "/api/v1/inspections/{inspection_id}"): {O, C, A},
    ("GET", "/api/v1/inspections/{inspection_id}/results"): {O, C, A, P},
    ("POST", "/api/v1/inspections/{inspection_id}/validate"): {C, A},
    ("GET", "/api/v1/anomalies/{anomalie_id}"): {O, C, A},
    ("POST", "/api/v1/anomalies/{anomalie_id}/status"): {C, A},
    ("GET", "/api/v1/devices"): {O, C, A},
    ("GET", "/api/v1/devices/{device_id}/health"): {O, C, A},
    ("GET", "/api/v1/system/health"): {O, C, A, P},
    ("GET", "/api/v1/system/state"): {O, C, A},
    ("GET", "/api/v1/system/journal"): {A},
    ("POST", "/api/v1/wash/authorize"): {O, C, A},
    ("POST", "/api/v1/wash/reject"): {O, C, A},
    ("GET", "/api/v1/wash/status"): {O, C, A, P},
}


def _chemin_concret(gabarit: str) -> str:
    return (
        gabarit.replace("{passage_id}", "p-inexistant")
        .replace("{scan_id}", "s-inexistant")
        .replace("{inspection_id}", "i-inexistant")
        .replace("{anomalie_id}", "a-inexistant")
        .replace("{device_id}", "d-inexistant")
    )


def _appeler(client, methode: str, gabarit: str, entetes: dict):
    chemin = _chemin_concret(gabarit)
    if methode == "GET":
        return client.get(chemin, headers=entetes)
    return client.post(chemin, json={}, headers=entetes)


@exigence("EXG-API-011")
def test_chaque_route_de_l_app_est_couverte_par_la_matrice(app):
    """Aucune route métier non déclarée : couverture exacte, pas d'oubli."""
    routes_app = routes_metier(app)
    assert routes_app == set(MATRICE_ATTENDUE)
    assert set(MATRICE_ACCES) == set(MATRICE_ATTENDUE)


@exigence("EXG-API-010")
@pytest.mark.parametrize("methode,gabarit", sorted(MATRICE_ATTENDUE))
def test_401_sans_cle(client, methode, gabarit):
    reponse = _appeler(client, methode, gabarit, {})
    assert reponse.status_code == 401, (methode, gabarit, reponse.text)


@exigence("EXG-API-010")
@pytest.mark.parametrize("methode,gabarit", sorted(MATRICE_ATTENDUE))
def test_401_cle_inconnue(client, methode, gabarit):
    reponse = _appeler(client, methode, gabarit, {"X-Api-Key": "cle-revoquee"})
    assert reponse.status_code == 401, (methode, gabarit, reponse.text)


@exigence("EXG-API-011")
@pytest.mark.parametrize("role", TOUS, ids=lambda r: r.value)
@pytest.mark.parametrize("methode,gabarit", sorted(MATRICE_ATTENDUE))
def test_matrice_des_roles(client, methode, gabarit, role):
    reponse = _appeler(client, methode, gabarit, en_tete(role))
    if role in MATRICE_ATTENDUE[(methode, gabarit)]:
        assert reponse.status_code not in (401, 403), (
            methode, gabarit, role, reponse.text,
        )
    else:
        assert reponse.status_code == 403, (methode, gabarit, role, reponse.text)


@exigence("EXG-API-011")
def test_403_explique_le_role_minimal(client, partenaire):
    reponse = client.get("/api/v1/passages", headers=partenaire)
    assert reponse.status_code == 403
    assert "partenaire" in reponse.json()["detail"]


@exigence("EXG-API-010")
def test_401_avant_toute_validation_de_corps(client):
    """La sécurité prime : corps invalide + pas de clé -> 401, pas 422."""
    reponse = client.post("/api/v1/scans/start", json={"type": "INVALIDE"})
    assert reponse.status_code == 401

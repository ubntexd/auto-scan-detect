"""EXG-API-013 — journalisation de tous les appels, journal consultable.

Chaque entrée porte exactement : appelant, ressource, action, résultat,
horodatage (fourni par l'horloge injectée). Les refus (400/401/403) sont
journalisés comme les succès.
"""

from __future__ import annotations

import pytest

from api_autoscan import EntreeJournal

from conftest import HORODATAGE_FIXE

exigence = pytest.mark.exigence


@exigence("EXG-API-013")
def test_appel_nominal_journalise_exactement(app, client, operateur):
    client.get("/api/v1/system/health", headers=operateur)
    assert app.state.journal.entrees() == (
        EntreeJournal(
            appelant="poste-operateur-1",
            ressource="/api/v1/system/health",
            action="GET",
            resultat=200,
            horodatage=HORODATAGE_FIXE,
        ),
    )


@exigence("EXG-API-013")
def test_horodatage_suit_l_horloge_injectee(app, client, operateur, horloge):
    horloge.valeur = "2026-08-02T11:30:00+00:00"
    client.get("/api/v1/devices", headers=operateur)
    assert app.state.journal.entrees()[-1].horodatage == "2026-08-02T11:30:00+00:00"


@exigence("EXG-API-013")
def test_refus_401_journalise_appelant_anonyme(app, client):
    client.get("/api/v1/passages")
    (entree,) = app.state.journal.entrees()
    assert entree == EntreeJournal(
        appelant="anonyme",
        ressource="/api/v1/passages",
        action="GET",
        resultat=401,
        horodatage=HORODATAGE_FIXE,
    )


@exigence("EXG-API-013")
def test_refus_403_journalise_avec_le_nom_de_l_appelant(app, client, partenaire):
    client.post("/api/v1/wash/authorize", json={}, headers=partenaire)
    (entree,) = app.state.journal.entrees()
    assert entree.appelant == "rohan-wash"
    assert entree.action == "POST"
    assert entree.ressource == "/api/v1/wash/authorize"
    assert entree.resultat == 403


@exigence("EXG-API-013")
def test_refus_400_exg_api_014_est_aussi_journalise(app, client, operateur):
    client.get("/api/v1/passages", params={"plaque": "AA123BB"}, headers=operateur)
    (entree,) = app.state.journal.entrees()
    assert entree.resultat == 400
    assert entree.appelant == "poste-operateur-1"


@exigence("EXG-API-013")
def test_journal_ordonne_et_complet_sur_plusieurs_appels(app, client, operateur, admin):
    client.get("/api/v1/system/health", headers=operateur)
    client.get("/api/v1/devices", headers=admin)
    client.get("/api/v1/system/state")  # 401
    ressources = [e.ressource for e in app.state.journal.entrees()]
    resultats = [e.resultat for e in app.state.journal.entrees()]
    assert ressources == [
        "/api/v1/system/health",
        "/api/v1/devices",
        "/api/v1/system/state",
    ]
    assert resultats == [200, 200, 401]


@exigence("EXG-API-013")
def test_journal_consultable_par_l_admin_via_l_api(client, operateur, admin):
    client.get("/api/v1/system/health", headers=operateur)
    reponse = client.get("/api/v1/system/journal", headers=admin)
    assert reponse.status_code == 200
    entrees = reponse.json()
    # L'appel santé + la consultation elle-même sont dans le journal ?
    # Non : la consultation est journalisée APRÈS l'envoi de sa réponse.
    assert entrees == [
        {
            "appelant": "poste-operateur-1",
            "ressource": "/api/v1/system/health",
            "action": "GET",
            "resultat": 200,
            "horodatage": HORODATAGE_FIXE,
        }
    ]


@exigence("EXG-API-013")
def test_la_consultation_du_journal_est_elle_meme_journalisee(app, client, admin):
    client.get("/api/v1/system/journal", headers=admin)
    (entree,) = app.state.journal.entrees()
    assert entree.ressource == "/api/v1/system/journal"
    assert entree.appelant == "admin-systeme"
    assert entree.resultat == 200

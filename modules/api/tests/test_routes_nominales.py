"""Oracle §3 — nominal par route (§34.1, périmètre v1) sur dépôts injectés."""

from __future__ import annotations

import pytest

from conftest import HORODATAGE_FIXE, creer_passage

exigence = pytest.mark.exigence


# ---------------------------------------------------------------- passages
@exigence("EXG-API-001")
def test_creation_de_passage_nominale(client, operateur):
    passage = creer_passage(client, operateur, plaque="AA123BB")
    assert passage["etat"] == "OUVERT"
    assert passage["cree_le"] == HORODATAGE_FIXE
    assert passage["identification"]["plaque"] == "AA123BB"
    assert passage["politique_defaillance"] == "DEGRADED"  # [DÉFAUT] ANNEXE C
    assert passage["versions"] == {
        "contrats": "1.0.0",
        "regles_verdict": "regles-verdict-v1",
    }
    assert passage["id"]


@exigence("EXG-API-001")
def test_politique_de_defaillance_hors_contrat_422(client, operateur):
    reponse = client.post(
        "/api/v1/passages",
        json={"politique_defaillance": "IGNORER"},
        headers=operateur,
    )
    assert reponse.status_code == 422


@exigence("EXG-API-001")
def test_liste_et_lecture_de_passage(client, operateur):
    cree = creer_passage(client, operateur)
    liste = client.get("/api/v1/passages", headers=operateur).json()
    assert [p["id"] for p in liste] == [cree["id"]]
    lu = client.get(f"/api/v1/passages/{cree['id']}", headers=operateur)
    assert lu.status_code == 200
    assert lu.json() == cree


@exigence("EXG-API-001")
def test_passage_inconnu_404(client, operateur):
    assert client.get("/api/v1/passages/absent", headers=operateur).status_code == 404


@exigence("EXG-API-001")
def test_cloture_de_passage(client, operateur):
    passage = creer_passage(client, operateur)
    clos = client.post(
        f"/api/v1/passages/{passage['id']}/close", headers=operateur
    )
    assert clos.status_code == 200
    assert clos.json()["etat"] == "CLOS_INCOMPLET"
    assert clos.json()["clos_le"] == HORODATAGE_FIXE


# ------------------------------------------------------------------- scans
def _demarrer_scan(client, entetes, passage_id, type_scan="AVANT"):
    reponse = client.post(
        "/api/v1/scans/start",
        json={"passage_id": passage_id, "type": type_scan},
        headers=entetes,
    )
    assert reponse.status_code == 201, reponse.text
    return reponse.json()


@exigence("EXG-API-001")
def test_cycle_scan_avant_puis_apres(client, operateur):
    passage = creer_passage(client, operateur)
    scan_avant = _demarrer_scan(client, operateur, passage["id"], "AVANT")
    assert scan_avant["statut_completude"] == "INCOMPLET"
    assert scan_avant["position"]["essais"] == 1
    etat = client.get(f"/api/v1/passages/{passage['id']}", headers=operateur).json()
    assert etat["etat"] == "AVANT_EN_COURS"

    fini = client.post(
        f"/api/v1/scans/{scan_avant['id']}/complete", headers=operateur
    ).json()
    assert fini["statut_completude"] == "COMPLET"
    etat = client.get(f"/api/v1/passages/{passage['id']}", headers=operateur).json()
    assert etat["etat"] == "WAITING_AFTER"
    assert etat["scan_avant_id"] == scan_avant["id"]

    scan_apres = _demarrer_scan(client, operateur, passage["id"], "APRES")
    client.post(f"/api/v1/scans/{scan_apres['id']}/complete", headers=operateur)
    etat = client.get(f"/api/v1/passages/{passage['id']}", headers=operateur).json()
    assert etat["etat"] == "COMPARING"
    assert etat["scan_apres_id"] == scan_apres["id"]


@exigence("EXG-API-001")
def test_reessai_de_scan_incremente_les_essais(client, operateur):
    passage = creer_passage(client, operateur)
    scan = _demarrer_scan(client, operateur, passage["id"])
    reessaye = client.post(
        f"/api/v1/scans/{scan['id']}/retry", headers=operateur
    ).json()
    assert reessaye["position"]["essais"] == 2
    assert reessaye["statut_completude"] == "INCOMPLET"
    relu = client.get(f"/api/v1/scans/{scan['id']}", headers=operateur).json()
    assert relu["position"]["essais"] == 2


@exigence("EXG-API-001")
def test_scan_sur_passage_inconnu_404(client, operateur):
    reponse = client.post(
        "/api/v1/scans/start",
        json={"passage_id": "absent", "type": "AVANT"},
        headers=operateur,
    )
    assert reponse.status_code == 404


@exigence("EXG-API-001")
def test_type_de_scan_hors_contrat_422(client, operateur):
    passage = creer_passage(client, operateur)
    reponse = client.post(
        "/api/v1/scans/start",
        json={"passage_id": passage["id"], "type": "PENDANT"},
        headers=operateur,
    )
    assert reponse.status_code == 422


# ------------------------------------------------------------- inspections
@pytest.fixture()
def inspection(depots):
    element = {
        "id": "insp-1",
        "passage_id": "p-1",
        "anomalies": ["ano-1"],
        "verdict": {"verdict": "CONFORME", "version_regles": "regles-verdict-v1"},
    }
    depots.inspections.ajouter(element)
    return element


@exigence("EXG-API-001")
def test_lecture_d_inspection(client, operateur, inspection):
    reponse = client.get("/api/v1/inspections/insp-1", headers=operateur)
    assert reponse.status_code == 200
    assert reponse.json()["id"] == "insp-1"
    assert (
        client.get("/api/v1/inspections/absent", headers=operateur).status_code
        == 404
    )


@exigence("EXG-API-001")
def test_resultats_d_inspection(client, partenaire, inspection):
    reponse = client.get("/api/v1/inspections/insp-1/results", headers=partenaire)
    assert reponse.status_code == 200
    assert reponse.json() == {
        "inspection_id": "insp-1",
        "anomalies": ["ano-1"],
        "verdict": {"verdict": "CONFORME", "version_regles": "regles-verdict-v1"},
    }


@exigence("EXG-API-011")
def test_validation_d_inspection_par_le_controleur(client, controleur, inspection):
    reponse = client.post(
        "/api/v1/inspections/insp-1/validate",
        json={"utilisateur": "controleur-qualite-1", "commentaire": "RAS"},
        headers=controleur,
    )
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["statut"] == "VALIDEE"
    assert corps["validation"] == {
        "utilisateur": "controleur-qualite-1",
        "date": HORODATAGE_FIXE,
        "commentaire": "RAS",
    }


# --------------------------------------------------------------- anomalies
@pytest.fixture()
def anomalie(depots):
    element = {"id": "ano-1", "scan_id": "s-1", "classe": "RAYURE",
               "statut": "TO_REVIEW"}
    depots.anomalies.ajouter(element)
    return element


@exigence("EXG-API-001")
def test_lecture_d_anomalie(client, operateur, anomalie):
    reponse = client.get("/api/v1/anomalies/ano-1", headers=operateur)
    assert reponse.status_code == 200
    assert reponse.json()["classe"] == "RAYURE"


@exigence("EXG-API-011")
def test_changement_de_statut_d_anomalie_avec_revue(client, controleur, anomalie):
    reponse = client.post(
        "/api/v1/anomalies/ano-1/status",
        json={
            "statut": "CONFIRMED",
            "utilisateur": "controleur-qualite-1",
            "motif": "rayure confirmée sur vue téléobjectif",
        },
        headers=controleur,
    )
    assert reponse.status_code == 200
    corps = reponse.json()
    assert corps["statut"] == "CONFIRMED"
    assert corps["revue"] == {
        "utilisateur": "controleur-qualite-1",
        "date": HORODATAGE_FIXE,
        "motif": "rayure confirmée sur vue téléobjectif",
    }


@exigence("EXG-API-001")
def test_statut_d_anomalie_hors_contrat_422(client, controleur, anomalie):
    reponse = client.post(
        "/api/v1/anomalies/ano-1/status",
        json={"statut": "PEUT_ETRE", "utilisateur": "x", "motif": "y"},
        headers=controleur,
    )
    assert reponse.status_code == 422


# ----------------------------------------------------------------- devices
@exigence("EXG-API-001")
def test_liste_et_sante_des_devices(client, operateur, depots):
    depots.devices.ajouter({"id": "term-1", "sante": "OK"})
    depots.devices.ajouter({"id": "term-2", "sante": "DEGRADEE"})
    liste = client.get("/api/v1/devices", headers=operateur).json()
    assert {d["id"] for d in liste} == {"term-1", "term-2"}
    sante = client.get("/api/v1/devices/term-2/health", headers=operateur)
    assert sante.json() == {"device_id": "term-2", "sante": "DEGRADEE"}
    assert (
        client.get("/api/v1/devices/absent/health", headers=operateur).status_code
        == 404
    )


# ------------------------------------------------------------------ system
@exigence("EXG-API-001")
def test_sante_et_etat_du_systeme(client, operateur, depots):
    sante = client.get("/api/v1/system/health", headers=operateur).json()
    assert sante == {"statut": "OK", "horodatage": HORODATAGE_FIXE}

    creer_passage(client, operateur)
    etat = client.get("/api/v1/system/state", headers=operateur).json()
    assert etat == {"portique": "READY", "passages_ouverts": 1}


@exigence("EXG-API-001")
def test_etat_du_portique_reflete_le_depot_injecte(client, operateur, depots):
    depots.etat_portique = "MAINTENANCE"
    etat = client.get("/api/v1/system/state", headers=operateur).json()
    assert etat["portique"] == "MAINTENANCE"


# -------------------------------------------------------------------- wash
@exigence("EXG-API-001")
def test_avis_de_lavage_autorise_puis_statut(client, operateur, partenaire):
    passage = creer_passage(client, operateur)
    avis = client.post(
        "/api/v1/wash/authorize",
        json={"passage_id": passage["id"]},
        headers=operateur,
    )
    assert avis.status_code == 201
    assert avis.json()["avis"] == "AUTORISE"
    assert avis.json()["horodatage"] == HORODATAGE_FIXE

    statut = client.get("/api/v1/wash/status", headers=partenaire).json()
    assert [a["avis"] for a in statut["avis"]] == ["AUTORISE"]
    assert statut["avis"][0]["passage_id"] == passage["id"]


@exigence("EXG-API-001")
def test_refus_de_lavage_exige_un_motif(client, operateur):
    passage = creer_passage(client, operateur)
    sans_motif = client.post(
        "/api/v1/wash/reject", json={"passage_id": passage["id"]}, headers=operateur
    )
    assert sans_motif.status_code == 422
    refus = client.post(
        "/api/v1/wash/reject",
        json={"passage_id": passage["id"], "motif": "salissure persistante"},
        headers=operateur,
    )
    assert refus.status_code == 201
    assert refus.json()["avis"] == "REFUSE"
    assert refus.json()["motif"] == "salissure persistante"


@exigence("EXG-API-001")
def test_avis_de_lavage_sur_passage_inconnu_404(client, operateur):
    reponse = client.post(
        "/api/v1/wash/authorize", json={"passage_id": "absent"}, headers=operateur
    )
    assert reponse.status_code == 404


# ------------------------------------------------------- dépôts injectables
@exigence("EXG-API-001")
def test_les_depots_injectes_sont_bien_la_source_des_donnees(client, operateur, depots):
    passage = creer_passage(client, operateur)
    assert depots.passages.obtenir(passage["id"]) is not None
    assert len(depots.passages) == 1

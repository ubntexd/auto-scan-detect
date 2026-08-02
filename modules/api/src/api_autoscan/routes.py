"""Routes §34.1 (périmètre v1 de la MISSION) sur dépôts en mémoire.

Chaque route est protégée par la règle qu'elle déclare dans
`securite.MATRICE_ACCES` (moindre privilège, EXG-API-011).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from .depots import Depots
from .modeles import (
    AvisLavage,
    ChangementStatutAnomalie,
    CreationPassage,
    DemarrageScan,
    RecherchePlaque,
    ValidationInspection,
)
from .securite import garde


class RejetLavage(AvisLavage):
    motif: str  # motif obligatoire pour un refus


def _proteger(methode: str, chemin: str) -> list:
    return [Depends(garde(methode, chemin))]


def _depots(request: Request) -> Depots:
    return request.app.state.depots


def _horloge(request: Request) -> str:
    return request.app.state.config.horloge()


def _nouvel_id() -> str:
    return uuid.uuid4().hex  # non séquentiel, exposable (EXG-BDD-003)


def _ou_404(element: dict | None, nature: str) -> dict:
    if element is None:
        raise HTTPException(status_code=404, detail=f"{nature} inconnu(e).")
    return element


# ---------------------------------------------------------------- passages
routeur_passages = APIRouter(prefix="/passages", tags=["passages"])


@routeur_passages.post(
    "", status_code=201, dependencies=_proteger("POST", "/api/v1/passages")
)
def creer_passage(corps: CreationPassage, request: Request) -> dict:
    config = request.app.state.config
    passage = {
        "id": _nouvel_id(),
        "etat": "OUVERT",
        "cree_le": _horloge(request),
        "identification": {"plaque": corps.plaque},
        "scan_avant_id": None,
        "scan_apres_id": None,
        "anomalies": [],
        "verdict_id": None,
        "politique_defaillance": corps.politique_defaillance,
        "versions": {
            "contrats": config.version_contrats,
            "regles_verdict": config.version_regles_verdict,
        },
    }
    return _depots(request).passages.ajouter(passage)


@routeur_passages.get("", dependencies=_proteger("GET", "/api/v1/passages"))
def lister_passages(request: Request) -> list[dict]:
    return _depots(request).passages.lister()


@routeur_passages.post(
    "/search", dependencies=_proteger("POST", "/api/v1/passages/search")
)
def rechercher_passages(corps: RecherchePlaque, request: Request) -> list[dict]:
    """Recherche par plaque — en POST body UNIQUEMENT (EXG-API-014)."""
    return [
        p
        for p in _depots(request).passages.lister()
        if p["identification"].get("plaque") == corps.plaque
    ]


@routeur_passages.get(
    "/{passage_id}", dependencies=_proteger("GET", "/api/v1/passages/{passage_id}")
)
def obtenir_passage(passage_id: str, request: Request) -> dict:
    return _ou_404(_depots(request).passages.obtenir(passage_id), "passage")


@routeur_passages.post(
    "/{passage_id}/close",
    dependencies=_proteger("POST", "/api/v1/passages/{passage_id}/close"),
)
def clore_passage(passage_id: str, request: Request) -> dict:
    passage = _ou_404(_depots(request).passages.obtenir(passage_id), "passage")
    if passage["etat"] != "REPORT_READY":
        passage["etat"] = "CLOS_INCOMPLET"
    passage["clos_le"] = _horloge(request)
    return passage


# ------------------------------------------------------------------- scans
routeur_scans = APIRouter(prefix="/scans", tags=["scans"])

_ETAT_DOSSIER_AU_DEMARRAGE = {"AVANT": "AVANT_EN_COURS", "APRES": "AFTER_PROCESSING"}
_ETAT_DOSSIER_A_LA_FIN = {"AVANT": "WAITING_AFTER", "APRES": "COMPARING"}
_CHAMP_SCAN_PAR_TYPE = {"AVANT": "scan_avant_id", "APRES": "scan_apres_id"}


@routeur_scans.post(
    "/start", status_code=201, dependencies=_proteger("POST", "/api/v1/scans/start")
)
def demarrer_scan(corps: DemarrageScan, request: Request) -> dict:
    depots = _depots(request)
    passage = _ou_404(depots.passages.obtenir(corps.passage_id), "passage")
    scan = {
        "id": _nouvel_id(),
        "passage_id": passage["id"],
        "type": corps.type,
        "position": {"essais": 1},
        "images": [],
        "statut_completude": "INCOMPLET",
        "demarre_le": _horloge(request),
    }
    passage["etat"] = _ETAT_DOSSIER_AU_DEMARRAGE[corps.type]
    return depots.scans.ajouter(scan)


@routeur_scans.post(
    "/{scan_id}/complete",
    dependencies=_proteger("POST", "/api/v1/scans/{scan_id}/complete"),
)
def terminer_scan(scan_id: str, request: Request) -> dict:
    depots = _depots(request)
    scan = _ou_404(depots.scans.obtenir(scan_id), "scan")
    scan["statut_completude"] = "COMPLET"
    passage = depots.passages.obtenir(scan["passage_id"])
    if passage is not None:
        passage[_CHAMP_SCAN_PAR_TYPE[scan["type"]]] = scan["id"]
        passage["etat"] = _ETAT_DOSSIER_A_LA_FIN[scan["type"]]
    return scan


@routeur_scans.post(
    "/{scan_id}/retry",
    dependencies=_proteger("POST", "/api/v1/scans/{scan_id}/retry"),
)
def reessayer_scan(scan_id: str, request: Request) -> dict:
    scan = _ou_404(_depots(request).scans.obtenir(scan_id), "scan")
    scan["position"]["essais"] += 1
    scan["statut_completude"] = "INCOMPLET"
    return scan


@routeur_scans.get(
    "/{scan_id}", dependencies=_proteger("GET", "/api/v1/scans/{scan_id}")
)
def obtenir_scan(scan_id: str, request: Request) -> dict:
    return _ou_404(_depots(request).scans.obtenir(scan_id), "scan")


# ------------------------------------------------------------- inspections
routeur_inspections = APIRouter(prefix="/inspections", tags=["inspections"])


@routeur_inspections.get(
    "/{inspection_id}",
    dependencies=_proteger("GET", "/api/v1/inspections/{inspection_id}"),
)
def obtenir_inspection(inspection_id: str, request: Request) -> dict:
    return _ou_404(_depots(request).inspections.obtenir(inspection_id), "inspection")


@routeur_inspections.get(
    "/{inspection_id}/results",
    dependencies=_proteger("GET", "/api/v1/inspections/{inspection_id}/results"),
)
def resultats_inspection(inspection_id: str, request: Request) -> dict:
    inspection = _ou_404(
        _depots(request).inspections.obtenir(inspection_id), "inspection"
    )
    return {
        "inspection_id": inspection["id"],
        "anomalies": inspection.get("anomalies", []),
        "verdict": inspection.get("verdict"),
    }


@routeur_inspections.post(
    "/{inspection_id}/validate",
    dependencies=_proteger("POST", "/api/v1/inspections/{inspection_id}/validate"),
)
def valider_inspection(
    inspection_id: str, corps: ValidationInspection, request: Request
) -> dict:
    inspection = _ou_404(
        _depots(request).inspections.obtenir(inspection_id), "inspection"
    )
    inspection["validation"] = {
        "utilisateur": corps.utilisateur,
        "date": _horloge(request),
        "commentaire": corps.commentaire,
    }
    inspection["statut"] = "VALIDEE"
    return inspection


# --------------------------------------------------------------- anomalies
routeur_anomalies = APIRouter(prefix="/anomalies", tags=["anomalies"])


@routeur_anomalies.get(
    "/{anomalie_id}",
    dependencies=_proteger("GET", "/api/v1/anomalies/{anomalie_id}"),
)
def obtenir_anomalie(anomalie_id: str, request: Request) -> dict:
    return _ou_404(_depots(request).anomalies.obtenir(anomalie_id), "anomalie")


@routeur_anomalies.post(
    "/{anomalie_id}/status",
    dependencies=_proteger("POST", "/api/v1/anomalies/{anomalie_id}/status"),
)
def changer_statut_anomalie(
    anomalie_id: str, corps: ChangementStatutAnomalie, request: Request
) -> dict:
    anomalie = _ou_404(_depots(request).anomalies.obtenir(anomalie_id), "anomalie")
    anomalie["statut"] = corps.statut
    anomalie["revue"] = {
        "utilisateur": corps.utilisateur,
        "date": _horloge(request),
        "motif": corps.motif,
    }
    return anomalie


# ----------------------------------------------------------------- devices
routeur_devices = APIRouter(prefix="/devices", tags=["devices"])


@routeur_devices.get("", dependencies=_proteger("GET", "/api/v1/devices"))
def lister_devices(request: Request) -> list[dict]:
    return _depots(request).devices.lister()


@routeur_devices.get(
    "/{device_id}/health",
    dependencies=_proteger("GET", "/api/v1/devices/{device_id}/health"),
)
def sante_device(device_id: str, request: Request) -> dict:
    device = _ou_404(_depots(request).devices.obtenir(device_id), "dispositif")
    return {"device_id": device["id"], "sante": device.get("sante", "INCONNUE")}


# ------------------------------------------------------------------ system
routeur_system = APIRouter(prefix="/system", tags=["system"])


@routeur_system.get("/health", dependencies=_proteger("GET", "/api/v1/system/health"))
def sante_systeme(request: Request) -> dict:
    return {"statut": "OK", "horodatage": _horloge(request)}


@routeur_system.get("/state", dependencies=_proteger("GET", "/api/v1/system/state"))
def etat_systeme(request: Request) -> dict:
    depots = _depots(request)
    return {
        "portique": depots.etat_portique,
        "passages_ouverts": sum(
            1
            for p in depots.passages.lister()
            if p["etat"] not in ("CLOS_INCOMPLET", "REPORT_READY")
        ),
    }


@routeur_system.get(
    "/journal", dependencies=_proteger("GET", "/api/v1/system/journal")
)
def journal_appels(request: Request) -> list[dict]:
    """Consultation du journal EXG-API-013 (admin uniquement)."""
    return [e.en_dict() for e in request.app.state.journal.entrees()]


# -------------------------------------------------------------------- wash
routeur_wash = APIRouter(prefix="/wash", tags=["wash"])


def _emettre_avis(request: Request, corps: AvisLavage, avis: str) -> dict:
    depots = _depots(request)
    passage = _ou_404(depots.passages.obtenir(corps.passage_id), "passage")
    emis = {
        "id": _nouvel_id(),
        "passage_id": passage["id"],
        "avis": avis,  # EXG-INT-005 : un AVIS ; la décision reste à ROHAN-Wash
        "motif": corps.motif,
        "horodatage": _horloge(request),
    }
    return depots.avis_lavage.ajouter(emis)


@routeur_wash.post(
    "/authorize",
    status_code=201,
    dependencies=_proteger("POST", "/api/v1/wash/authorize"),
)
def autoriser_lavage(corps: AvisLavage, request: Request) -> dict:
    return _emettre_avis(request, corps, "AUTORISE")


@routeur_wash.post(
    "/reject", status_code=201, dependencies=_proteger("POST", "/api/v1/wash/reject")
)
def refuser_lavage(corps: RejetLavage, request: Request) -> dict:
    return _emettre_avis(request, corps, "REFUSE")


@routeur_wash.get("/status", dependencies=_proteger("GET", "/api/v1/wash/status"))
def statut_lavage(request: Request) -> dict:
    return {"avis": _depots(request).avis_lavage.lister()}


ROUTEURS = [
    routeur_passages,
    routeur_scans,
    routeur_inspections,
    routeur_anomalies,
    routeur_devices,
    routeur_system,
    routeur_wash,
]

"""Authentification X-Api-Key et autorisation par rôle (EXG-API-010/011).

La MATRICE_ACCES est la source unique des règles : chaque route y déclare
son rôle minimal (moindre privilège) et si le rôle `partenaire` y est
explicitement admis. 401 sans clé (ou clé inconnue), 403 rôle insuffisant.
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException, Request

from .roles import Role, autorise

EN_TETE_CLE = "X-Api-Key"


@dataclass(frozen=True)
class RegleAcces:
    role_minimal: Role
    partenaire_ok: bool = False


# (méthode, chemin gabarit) -> règle. Moindre privilège (EXG-API-011) :
# - consultation et conduite du cycle (§37.1) : operateur ;
# - validation d'inspection / statut d'anomalie (ANNEXE B « Contrôleur
#   qualité — validation anomalie ») : controleur ;
# - journal des appels : admin seul ;
# - partenaire : uniquement recherche par plaque, résultats d'inspection,
#   santé système et statut lavage (accès « Limitée », EXG-INT-005/008).
MATRICE_ACCES: dict[tuple[str, str], RegleAcces] = {
    ("POST", "/api/v1/passages"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/passages"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/passages/{passage_id}"): RegleAcces(Role.OPERATEUR),
    ("POST", "/api/v1/passages/{passage_id}/close"): RegleAcces(Role.OPERATEUR),
    ("POST", "/api/v1/passages/search"): RegleAcces(
        Role.OPERATEUR, partenaire_ok=True
    ),
    ("POST", "/api/v1/scans/start"): RegleAcces(Role.OPERATEUR),
    ("POST", "/api/v1/scans/{scan_id}/complete"): RegleAcces(Role.OPERATEUR),
    ("POST", "/api/v1/scans/{scan_id}/retry"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/scans/{scan_id}"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/inspections/{inspection_id}"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/inspections/{inspection_id}/results"): RegleAcces(
        Role.OPERATEUR, partenaire_ok=True
    ),
    ("POST", "/api/v1/inspections/{inspection_id}/validate"): RegleAcces(
        Role.CONTROLEUR
    ),
    ("GET", "/api/v1/anomalies/{anomalie_id}"): RegleAcces(Role.OPERATEUR),
    ("POST", "/api/v1/anomalies/{anomalie_id}/status"): RegleAcces(Role.CONTROLEUR),
    ("GET", "/api/v1/devices"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/devices/{device_id}/health"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/system/health"): RegleAcces(Role.OPERATEUR, partenaire_ok=True),
    ("GET", "/api/v1/system/state"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/system/journal"): RegleAcces(Role.ADMIN),
    ("POST", "/api/v1/wash/authorize"): RegleAcces(Role.OPERATEUR),
    ("POST", "/api/v1/wash/reject"): RegleAcces(Role.OPERATEUR),
    ("GET", "/api/v1/wash/status"): RegleAcces(Role.OPERATEUR, partenaire_ok=True),
}


def identifier_appelant(request: Request) -> str:
    """Nom du porteur de la clé, ou « anonyme » (pour le journal)."""
    cle = request.headers.get(EN_TETE_CLE)
    info = request.app.state.config.cles_api.get(cle) if cle else None
    return info.nom if info else "anonyme"


def garde(methode: str, chemin: str):
    """Dépendance FastAPI appliquant la règle déclarée pour la route."""
    regle = MATRICE_ACCES[(methode, chemin)]

    def dependance(request: Request):
        cle = request.headers.get(EN_TETE_CLE)
        cles_api = request.app.state.config.cles_api
        if not cle or cle not in cles_api:
            raise HTTPException(
                status_code=401,
                detail="Clé API absente ou inconnue : fournir l'en-tête "
                f"{EN_TETE_CLE} (EXG-API-010).",
            )
        info = cles_api[cle]
        if not autorise(info.role, regle.role_minimal, regle.partenaire_ok):
            raise HTTPException(
                status_code=403,
                detail=f"Rôle insuffisant : « {info.role.value} » ; minimum "
                f"requis « {regle.role_minimal.value} » (EXG-API-011).",
            )
        return info

    return dependance

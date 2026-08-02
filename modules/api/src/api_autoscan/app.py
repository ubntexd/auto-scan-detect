"""Fabrique d'application FastAPI de l'API centrale (§34, périmètre v1).

`creer_app(depots, config)` assemble :
- les routes §34.1 sous le préfixe /api/v1 (EXG-API-001) ;
- le garde-fou EXG-API-014 (aucune donnée personnelle en query string) ;
- le journal des appels EXG-API-013 (en mémoire, consultable via
  `app.state.journal` et GET /api/v1/system/journal, admin).

Tout est local : aucune dépendance ni appel réseau sortant (EXG-API-002).
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .config import ApiConfig
from .depots import Depots
from .journal import EntreeJournal, JournalAppels
from .routes import ROUTEURS
from .securite import identifier_appelant

PREFIXE_API = "/api/v1"

# EXG-API-014 : clés de query string interdites (données personnelles ou
# identifiants sensibles). Les recherches par plaque passent en POST body.
CLES_QUERY_INTERDITES = frozenset(
    {"plaque", "immatriculation", "plate", "telephone", "phone", "nom",
     "prenom", "email", "client", "client_id"}
)


def creer_app(depots: Depots, config: ApiConfig) -> FastAPI:
    app = FastAPI(
        title="AUTO-SCAN DETECT — API centrale",
        version="1.0.0",
        description="API REST §34, v1 (dépôts en mémoire).",
    )
    app.state.depots = depots
    app.state.config = config
    app.state.journal = JournalAppels()

    for routeur in ROUTEURS:
        app.include_router(routeur, prefix=PREFIXE_API)

    @app.middleware("http")
    async def garde_donnees_personnelles(request: Request, call_next):
        """EXG-API-014 : refuse toute donnée sensible en paramètre d'URL."""
        interdites = sorted(
            cle
            for cle in request.query_params.keys()
            if cle.lower() in CLES_QUERY_INTERDITES
        )
        if interdites:
            return JSONResponse(
                status_code=400,
                content={
                    "detail": "EXG-API-014 : donnée personnelle interdite en "
                    f"paramètre d'URL ({', '.join(interdites)}) ; utiliser le "
                    "corps d'une requête POST (ex. POST "
                    f"{PREFIXE_API}/passages/search)."
                },
            )
        return await call_next(request)

    @app.middleware("http")
    async def journaliser_appels(request: Request, call_next):
        """EXG-API-013 : journalise TOUS les appels, y compris 400/401/403.

        Ajouté en dernier, donc exécuté en premier (englobant) : il voit
        aussi les refus du garde-fou EXG-API-014.
        """
        reponse = await call_next(request)
        app.state.journal.consigner(
            EntreeJournal(
                appelant=identifier_appelant(request),
                ressource=request.url.path,
                action=request.method,
                resultat=reponse.status_code,
                horodatage=config.horloge(),
            )
        )
        return reponse

    return app

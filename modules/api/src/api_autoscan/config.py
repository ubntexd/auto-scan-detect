"""Configuration injectable de l'API (clés, horloge)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from .contrats import VERSION_CONTRATS
from .roles import Role


def _horloge_defaut() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class CleApi:
    """Une clé API machine (EXG-API-010) : porteur nommé + rôle."""

    nom: str
    role: Role


@dataclass
class ApiConfig:
    """Configuration injectée dans `creer_app`.

    - `cles_api` : valeur de l'en-tête X-Api-Key -> identité (EXG-API-010) ;
    - `horloge`  : horodatage injectable (EXG-API-013, testable) ;
    - `version_contrats` : reportée dans `versions.contrats` des passages.
    """

    cles_api: dict[str, CleApi] = field(default_factory=dict)
    horloge: Callable[[], str] = _horloge_defaut
    version_contrats: str = VERSION_CONTRATS
    version_regles_verdict: str = "regles-verdict-v1"

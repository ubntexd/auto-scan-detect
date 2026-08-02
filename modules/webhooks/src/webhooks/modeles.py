"""Modèles du module webhooks — stdlib pur, horloge STRICTEMENT logique.

Aucun ``time``/``sleep`` : le temps n'avance que par ``Horloge.avancer``
(appelée par ``Emetteur.tick``). Les horodatages UTC sont dérivés
déterministiquement de ``t_ms`` depuis une époque figée, comme dans les
modules de la couche 1 — deux rejeux identiques produisent des dates
identiques (oracle §3, déterminisme).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Mapping, Protocol

from .catalogue import StatutLivraison, TypeEvenementWebhook

# Époque figée de l'horloge logique (déterminisme, oracle §3).
EPOCH_LOGIQUE = datetime(2026, 1, 1, tzinfo=UTC)

#: Nom de l'en-tête portant la signature HMAC-SHA256 (EXG-RT-010).
EN_TETE_SIGNATURE = "X-Autoscan-Signature"


def horodatage_utc(t_ms: int) -> str:
    """Horodatage ISO 8601 UTC dérivé de l'horloge logique ``t_ms``."""
    instant = EPOCH_LOGIQUE + timedelta(milliseconds=t_ms)
    return instant.isoformat(timespec="milliseconds").replace("+00:00", "Z")


class ErreurWebhooks(Exception):
    """Base des erreurs du module — jamais de silence."""


class ErreurConfig(ErreurWebhooks):
    """Configuration invalide (secret vide, base <= 0, ...)."""


class ErreurTypeInconnu(ErreurWebhooks):
    """Type d'événement hors du catalogue §35.2."""


class ErreurIdDuplique(ErreurWebhooks):
    """Émission refusée : identifiant d'événement déjà connu."""


class ErreurEvenementInconnu(ErreurWebhooks):
    """rejouer(id) sur un identifiant jamais émis (EXG-RT-012)."""


class ErreurRejeuEnCours(ErreurWebhooks):
    """rejouer(id) refusé : l'événement est encore dans la file active."""


class Horloge:
    """Horloge logique stricte : monotone, en millisecondes entières."""

    def __init__(self, t_ms: int = 0) -> None:
        if not isinstance(t_ms, int) or isinstance(t_ms, bool) or t_ms < 0:
            raise ValueError("t_ms initial doit être un entier >= 0")
        self._t_ms = t_ms

    @property
    def t_ms(self) -> int:
        return self._t_ms

    def avancer(self, t_ms: int) -> None:
        if not isinstance(t_ms, int) or isinstance(t_ms, bool):
            raise TypeError("t_ms doit être un int")
        if t_ms < self._t_ms:
            raise ValueError(
                f"horloge logique non monotone ({t_ms} < {self._t_ms})"
            )
        self._t_ms = t_ms


@dataclass(frozen=True)
class ReponseLivraison:
    """Résultat d'un appel au transport."""

    succes: bool
    code: int = 0
    detail: str = ""


class Transport(Protocol):
    """Transport injecté (doublure en test, HTTP réel en production)."""

    def livrer(
        self, cible: str, corps: bytes, en_tetes: Mapping[str, str]
    ) -> ReponseLivraison:  # pragma: no cover - protocole
        ...


@dataclass(frozen=True)
class ConfigWebhooks:
    """Configuration de l'émetteur (EXG-RT-010/011).

    ``base_ms`` et ``facteur`` définissent la temporisation exponentielle :
    le délai avant la retentative k (k = 1, 2, ...) vaut
    ``base_ms * facteur ** (k - 1)``.
    """

    cible: str
    secret: str
    base_ms: int = 1_000
    facteur: int = 2
    max_tentatives: int = 5

    def __post_init__(self) -> None:
        if not self.cible:
            raise ErreurConfig("cible vide")
        if not self.secret:
            raise ErreurConfig("secret vide (signature EXG-RT-010)")
        if not isinstance(self.base_ms, int) or isinstance(self.base_ms, bool) or self.base_ms <= 0:
            raise ErreurConfig(f"base_ms doit être un entier > 0 (reçu {self.base_ms!r})")
        if not isinstance(self.facteur, int) or isinstance(self.facteur, bool) or self.facteur < 1:
            raise ErreurConfig(f"facteur doit être un entier >= 1 (reçu {self.facteur!r})")
        if (
            not isinstance(self.max_tentatives, int)
            or isinstance(self.max_tentatives, bool)
            or self.max_tentatives < 1
        ):
            raise ErreurConfig(
                f"max_tentatives doit être un entier >= 1 (reçu {self.max_tentatives!r})"
            )


@dataclass
class Evenement:
    """Événement webhook (EXG-RT-010).

    ``date`` est horodatée par l'émetteur (horloge logique) au moment de
    ``emettre`` ; ``numero_tentative`` et ``statut`` sont gérés par
    l'émetteur au fil des livraisons.
    """

    id: str
    type: TypeEvenementWebhook
    dossier_id: str
    donnees: Mapping[str, Any] = field(default_factory=dict)
    date: str = ""
    numero_tentative: int = 0
    statut: StatutLivraison = StatutLivraison.EN_ATTENTE


@dataclass(frozen=True)
class TentativeLivraison:
    """Entrée du journal des tentatives — aucune perte silencieuse."""

    evenement_id: str
    numero_tentative: int
    instant_ms: int
    succes: bool
    code: int
    detail: str


@dataclass(frozen=True)
class EntreeFile:
    """Entrée de la file consultable : prochaine échéance planifiée."""

    evenement_id: str
    prochaine_tentative: int
    echeance_ms: int


@dataclass(frozen=True)
class Alerte:
    """Alerte interne ``webhook.failed`` (EXG-RT-011)."""

    type: str
    evenement_id: str
    date: str
    detail: str

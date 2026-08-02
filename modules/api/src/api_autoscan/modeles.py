"""Corps de requête (pydantic). Les énumérations viennent du contrat."""

from __future__ import annotations

from pydantic import BaseModel, field_validator

from .contrats import POLITIQUES_DEFAILLANCE, STATUTS_ANOMALIE, TYPES_SCAN


def _valider_dans(valeur: str, admissibles: frozenset[str], nom: str) -> str:
    if valeur not in admissibles:
        raise ValueError(
            f"{nom} « {valeur} » hors contrat ; admissibles : "
            f"{sorted(admissibles)}"
        )
    return valeur


class CreationPassage(BaseModel):
    plaque: str | None = None
    politique_defaillance: str = "DEGRADED"

    @field_validator("politique_defaillance")
    @classmethod
    def _politique(cls, v: str) -> str:
        return _valider_dans(v, POLITIQUES_DEFAILLANCE, "politique_defaillance")


class RecherchePlaque(BaseModel):
    """EXG-API-014 : la plaque voyage dans le CORPS, jamais en query."""

    plaque: str


class DemarrageScan(BaseModel):
    passage_id: str
    type: str

    @field_validator("type")
    @classmethod
    def _type(cls, v: str) -> str:
        return _valider_dans(v, TYPES_SCAN, "type de scan")


class ValidationInspection(BaseModel):
    utilisateur: str
    commentaire: str | None = None


class ChangementStatutAnomalie(BaseModel):
    statut: str
    utilisateur: str
    motif: str

    @field_validator("statut")
    @classmethod
    def _statut(cls, v: str) -> str:
        return _valider_dans(v, STATUTS_ANOMALIE, "statut d'anomalie")


class AvisLavage(BaseModel):
    passage_id: str
    motif: str | None = None

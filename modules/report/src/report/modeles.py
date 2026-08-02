"""Structures d'entrée du module report.

``DonneesRapport`` est la photographie immuable d'UN dossier de passage,
telle que les modules amont la produisent. Le module report ne dépend
d'AUCUN module amont — il n'est pas composition root : c'est l'appelant
(orchestrateur, banc portique-sim) qui dérive ``DonneesRapport`` de ses
propres structures.

Dérivation depuis un ``TraceDossier`` de portique-sim (indicatif) ::

    dossier_id             <- f"dossier-{trace.indice}"
    complet                <- trace.complet
    modes_degrades         <- trace.modes_degrades
    statut_qc_avant/apres  <- trace.statut_qc_avant / trace.statut_qc_apres
    verdict                <- trace.verdict.verdict.value
    version_regles         <- trace.verdict.version_regles
    certifie               <- trace.verdict.certifie
    revue_humaine_requise  <- trace.verdict.revue_humaine_requise
    faces_non_comparables  <- (f.value for f in trace.verdict.faces_non_comparables)
    anomalies              <- (classe, statut, face, score) des anomalies triées
    table_detectabilite    <- table §10 de la config de fusion (classe -> mm)
    empreinte_sceau        <- sceau.empreinte du dossier scellé (EXG-TRC-006)
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

#: Motif strict d'une empreinte SHA-256 hexadécimale minuscule (EXG-TRC-006).
MOTIF_SHA256 = re.compile(r"^[a-f0-9]{64}$")


class ErreurCertification(ValueError):
    """Refus explicite de générer un rapport « certifié » non fondé
    (sceau absent, dossier dégradé ou incomplet — EXG-CYC-023)."""


def _exiger_chaine(valeur: object, nom: str) -> str:
    if not isinstance(valeur, str) or not valeur:
        raise ValueError(f"{nom} doit être une chaîne non vide : {valeur!r}")
    return valeur


def _exiger_score(valeur: object, nom: str) -> float:
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise ValueError(f"{nom} doit être un nombre : {valeur!r}")
    v = float(valeur)
    if not (0.0 <= v <= 1.0):  # NaN échoue aussi cette comparaison
        raise ValueError(f"{nom} doit être dans [0, 1] (NaN interdit) : {valeur!r}")
    return v


def _exiger_mm_positif(valeur: object, nom: str) -> float:
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise ValueError(f"{nom} doit être un nombre : {valeur!r}")
    v = float(valeur)
    if not math.isfinite(v) or v <= 0.0:
        raise ValueError(f"{nom} doit être un réel fini > 0 : {valeur!r}")
    return v


@dataclass(frozen=True)
class AnomalieRapport:
    """Anomalie telle qu'affichée au rapport : classe, statut, face et
    score de confiance TOUJOURS affiché (EXG-GEN-010)."""

    classe: str
    statut: str
    face: str
    confiance: float
    dimension_mm: float | None = None

    def __post_init__(self) -> None:
        _exiger_chaine(self.classe, "AnomalieRapport.classe")
        _exiger_chaine(self.statut, "AnomalieRapport.statut")
        _exiger_chaine(self.face, "AnomalieRapport.face")
        object.__setattr__(
            self, "confiance", _exiger_score(self.confiance, "AnomalieRapport.confiance")
        )
        if self.dimension_mm is not None:
            object.__setattr__(
                self,
                "dimension_mm",
                _exiger_mm_positif(self.dimension_mm, "AnomalieRapport.dimension_mm"),
            )


@dataclass(frozen=True)
class DonneesRapport:
    """Entrée unique des trois générateurs (JSON / ZIP / PDF).

    ``table_detectabilite`` : table §10 depuis la config (classe -> dimension
    minimale détectable en mm, EXG-PHY-051). ``empreinte_sceau`` : empreinte
    finale du chaînage du dossier scellé (EXG-TRC-006) ; ``None`` si le
    dossier n'est pas scellé — un rapport « certifié » est alors REFUSÉ.
    """

    dossier_id: str
    verdict: str
    version_regles: str
    certifie: bool
    complet: bool
    modes_degrades: tuple[str, ...]
    anomalies: tuple[AnomalieRapport, ...]
    zones_non_exploitables: tuple[str, ...]
    faces_non_comparables: tuple[str, ...]
    statut_qc_avant: str
    statut_qc_apres: str
    table_detectabilite: Mapping[str, float]
    empreinte_sceau: str | None = None
    revue_humaine_requise: bool = False
    plaque: str | None = None

    def __post_init__(self) -> None:
        _exiger_chaine(self.dossier_id, "DonneesRapport.dossier_id")
        _exiger_chaine(self.verdict, "DonneesRapport.verdict")
        _exiger_chaine(self.version_regles, "DonneesRapport.version_regles")
        _exiger_chaine(self.statut_qc_avant, "DonneesRapport.statut_qc_avant")
        _exiger_chaine(self.statut_qc_apres, "DonneesRapport.statut_qc_apres")
        for nom in ("certifie", "complet", "revue_humaine_requise"):
            if not isinstance(getattr(self, nom), bool):
                raise ValueError(f"DonneesRapport.{nom} doit être un booléen")
        for nom in ("modes_degrades", "zones_non_exploitables", "faces_non_comparables"):
            valeurs = getattr(self, nom)
            if not isinstance(valeurs, tuple):
                raise ValueError(f"DonneesRapport.{nom} doit être un tuple de chaînes")
            for v in valeurs:
                _exiger_chaine(v, f"DonneesRapport.{nom}[]")
        if not isinstance(self.anomalies, tuple) or not all(
            isinstance(a, AnomalieRapport) for a in self.anomalies
        ):
            raise ValueError("DonneesRapport.anomalies doit être un tuple d'AnomalieRapport")
        table: dict[str, float] = {}
        for classe, seuil in dict(self.table_detectabilite).items():
            _exiger_chaine(classe, "table_detectabilite (classe)")
            table[classe] = _exiger_mm_positif(seuil, f"table_detectabilite[{classe}]")
        object.__setattr__(self, "table_detectabilite", MappingProxyType(table))
        if self.empreinte_sceau is not None and not (
            isinstance(self.empreinte_sceau, str) and MOTIF_SHA256.match(self.empreinte_sceau)
        ):
            raise ValueError(
                "DonneesRapport.empreinte_sceau doit matcher ^[a-f0-9]{64}$ : "
                f"{self.empreinte_sceau!r}"
            )
        if self.plaque is not None:
            _exiger_chaine(self.plaque, "DonneesRapport.plaque")


def valider_generation(dossier: DonneesRapport) -> None:
    """Garde commune des trois générateurs : REFUS EXPLICITE de produire un
    rapport présenté comme « certifié » sans fondement (EXG-CYC-023).

    - certifié sans sceau : impossible (la référence d'intégrité EXG-TRC-006
      est la condition de la vérification a posteriori) ;
    - certifié avec mode dégradé ou dossier incomplet : impossible (un
      lavage en mode non nominal ne produit JAMAIS un rapport certifié).
    """
    if not isinstance(dossier, DonneesRapport):
        raise ValueError(f"dossier invalide : {type(dossier).__name__}")
    if dossier.certifie:
        if dossier.empreinte_sceau is None:
            raise ErreurCertification(
                "refus : rapport « certifié » sans sceau d'intégrité "
                "(EXG-TRC-006 / EXG-CYC-023)"
            )
        if dossier.modes_degrades:
            raise ErreurCertification(
                "refus : rapport « certifié » pour un dossier en mode dégradé "
                f"{', '.join(dossier.modes_degrades)} (EXG-CYC-023)"
            )
        if not dossier.complet:
            raise ErreurCertification(
                "refus : rapport « certifié » pour un dossier incomplet (EXG-CYC-023)"
            )

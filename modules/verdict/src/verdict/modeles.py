"""Modèles de données du module verdict.

Dataclasses gelées, sans E/S ni état : l'entrée est une photographie
immuable de ce que le pipeline a produit, la sortie est un constat
auditable. Les noms de champs suivent `contracts/schemas/verdict.schema.json`
quand ils existent (verdict, version_regles, revue_humaine_requise,
comparable/score par face).
"""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from .enums import (
    ClasseAnomalie,
    FaceVehicule,
    PolitiqueDefaillance,
    StatutAnomalie,
    Verdict,
)


@dataclass(frozen=True)
class Anomalie:
    """Anomalie telle que fournie par l'amont (detect-fuse / comparaison).

    `confiance` doit être un nombre dans [0, 1] : toute valeur NaN ou hors
    bornes est une violation du contrat d'appel et lève ValueError
    (jamais de silence — tour 2, point 3).
    """

    classe: ClasseAnomalie
    statut: StatutAnomalie
    face: FaceVehicule
    confiance: float

    def __post_init__(self) -> None:
        # NaN échoue toute comparaison : le test ci-dessous le rejette
        # au même titre que les valeurs hors [0, 1].
        if not (0.0 <= self.confiance <= 1.0):
            raise ValueError(
                "Anomalie.confiance doit être dans [0, 1] (NaN interdit) ; "
                f"reçu : {self.confiance!r} — violation du contrat d'appel."
            )


@dataclass(frozen=True)
class EtatFace:
    """État de comparabilité d'une face (EXG-IA-032 / EXG-IA-033).

    `score_recalage_ok` : le score de recalage est au-dessus du seuil.
    `comparable` : la face a pu être comparée AVANT/APRÈS.
    """

    score_recalage_ok: bool
    comparable: bool


@dataclass(frozen=True)
class EntreeVerdict:
    """Entrée de la table de décision — aucune E/S, tout est fourni.

    `faces` : mapping face → EtatFace ; un mapping vide signifie que le
    pipeline n'a produit aucune donnée de comparaison (pipeline incomplet,
    cf. QUESTIONS.md Q1).
    """

    politique: PolitiqueDefaillance
    dossier_complet: bool
    vues_obligatoires_valides: bool
    modes_degrades: tuple[str, ...]
    donnees_suffisantes: bool
    faces: Mapping[FaceVehicule, EtatFace]
    anomalies: tuple[Anomalie, ...] = ()

    def __post_init__(self) -> None:
        # Gel du mapping des faces : l'entrée est immuable de bout en bout.
        object.__setattr__(self, "faces", MappingProxyType(dict(self.faces)))


@dataclass(frozen=True)
class ResultatVerdict:
    """Sortie de la table de décision — constat auditable et versionné."""

    verdict: Verdict
    version_regles: str  # EXG-IA-042 : présent dans chaque résultat
    certifie: bool
    revue_humaine_requise: bool
    faces_non_comparables: tuple[FaceVehicule, ...] = ()
    motifs: tuple[str, ...] = ()
    constats_secondaires: tuple[Verdict, ...] = field(default=())

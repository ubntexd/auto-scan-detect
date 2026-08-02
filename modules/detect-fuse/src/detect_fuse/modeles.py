"""Types gelés du module detect-fuse.

`Detection` est l'entrée (une détection élémentaire, une modalité) ;
`AnomalieFusionnee` et `ResultatFusion` sont la sortie de `fusionner`.
Tout est immuable (frozen) et validé à la construction : un score NaN ou
hors [0, 1] est une erreur de contrat (EXG-GEN-010) → ValueError.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from detect_fuse.enums import ClasseAnomalie, FaceVehicule, Modalite, StatutAnomalie


def _exiger_score(valeur: object, nom: str) -> float:
    """EXG-GEN-010 — un score est un flottant fini dans [0, 1], sinon ValueError."""
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise ValueError(f"{nom} doit être un nombre, reçu {type(valeur).__name__}")
    v = float(valeur)
    if math.isnan(v) or not (0.0 <= v <= 1.0):
        raise ValueError(f"{nom} doit être dans [0, 1] et non NaN, reçu {valeur!r}")
    return v


def _exiger_positif(valeur: object, nom: str) -> float:
    """Grandeur physique strictement positive et finie, sinon ValueError."""
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise ValueError(f"{nom} doit être un nombre, reçu {type(valeur).__name__}")
    v = float(valeur)
    if not math.isfinite(v) or v <= 0.0:
        raise ValueError(f"{nom} doit être fini et > 0, reçu {valeur!r}")
    return v


def _exiger_membre(valeur: object, enum_type: type, nom: str) -> None:
    if not isinstance(valeur, enum_type):
        raise ValueError(
            f"{nom} doit être un {enum_type.__name__}, reçu {valeur!r}"
        )


@dataclass(frozen=True, slots=True)
class Bbox:
    """Boîte englobante en pixels image : (x_min, y_min) inclus, (x_max, y_max) exclus."""

    x_min: float
    y_min: float
    x_max: float
    y_max: float

    def __post_init__(self) -> None:
        for nom in ("x_min", "y_min", "x_max", "y_max"):
            v = getattr(self, nom)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
                raise ValueError(f"Bbox.{nom} doit être un nombre fini, reçu {v!r}")
            object.__setattr__(self, nom, float(v))
        if self.x_max <= self.x_min or self.y_max <= self.y_min:
            raise ValueError(
                f"Bbox dégénérée : ({self.x_min}, {self.y_min}, {self.x_max}, {self.y_max})"
            )

    @property
    def aire(self) -> float:
        return (self.x_max - self.x_min) * (self.y_max - self.y_min)

    def iou(self, autre: "Bbox") -> float:
        """Intersection sur union, dans [0, 1]."""
        ix = min(self.x_max, autre.x_max) - max(self.x_min, autre.x_min)
        iy = min(self.y_max, autre.y_max) - max(self.y_min, autre.y_min)
        if ix <= 0.0 or iy <= 0.0:
            return 0.0
        inter = ix * iy
        return inter / (self.aire + autre.aire - inter)

    def union(self, autre: "Bbox") -> "Bbox":
        """Boîte englobante des deux boîtes."""
        return Bbox(
            min(self.x_min, autre.x_min),
            min(self.y_min, autre.y_min),
            max(self.x_max, autre.x_max),
            max(self.y_max, autre.y_max),
        )


@dataclass(frozen=True, slots=True)
class Detection:
    """Détection élémentaire (une modalité, une image). Entrée de la fusion.

    Champs imposés par la fiche MISSION (gelée) : classe, modalite,
    score ∈ [0, 1] (NaN → ValueError), face, bbox, gsd_mm_px,
    dimension_estimee_mm, vue_ciblee.
    """

    classe: ClasseAnomalie
    modalite: Modalite
    score: float
    face: FaceVehicule
    bbox: Bbox
    gsd_mm_px: float
    dimension_estimee_mm: float
    vue_ciblee: bool = False

    def __post_init__(self) -> None:
        _exiger_membre(self.classe, ClasseAnomalie, "Detection.classe")
        _exiger_membre(self.modalite, Modalite, "Detection.modalite")
        _exiger_membre(self.face, FaceVehicule, "Detection.face")
        if not isinstance(self.bbox, Bbox):
            raise ValueError(f"Detection.bbox doit être une Bbox, reçu {self.bbox!r}")
        if not isinstance(self.vue_ciblee, bool):
            raise ValueError(
                f"Detection.vue_ciblee doit être un bool, reçu {self.vue_ciblee!r}"
            )
        object.__setattr__(self, "score", _exiger_score(self.score, "Detection.score"))
        object.__setattr__(
            self, "gsd_mm_px", _exiger_positif(self.gsd_mm_px, "Detection.gsd_mm_px")
        )
        object.__setattr__(
            self,
            "dimension_estimee_mm",
            _exiger_positif(self.dimension_estimee_mm, "Detection.dimension_estimee_mm"),
        )


@dataclass(frozen=True, slots=True)
class AnomalieFusionnee:
    """Anomalie issue de la fusion d'un groupe de détections (§26.3)."""

    classe: ClasseAnomalie
    statut: StatutAnomalie
    score_fusionne: float
    modalites: tuple[Modalite, ...]
    motifs: tuple[str, ...]
    dimension_estimee_mm: float
    face: FaceVehicule
    bbox: Bbox


@dataclass(frozen=True, slots=True)
class ResultatFusion:
    """Sortie de `fusionner`.

    `anomalies` : anomalies fusionnées, triées par score décroissant.
    `rejets` : détections des classes de rejet (REFLET, OMBRE,
    MARQUAGE_COMMERCIAL), fusionnées et retournées séparément avec motif
    (règle 8, EXG-IA-020) — jamais dans `anomalies`.
    """

    anomalies: tuple[AnomalieFusionnee, ...] = field(default_factory=tuple)
    rejets: tuple[AnomalieFusionnee, ...] = field(default_factory=tuple)

"""Types d'entrée/sortie du module registration (§28).

Le résidu RMS est TOUJOURS exposé (EXG-IA-031) : fini quand une
estimation a eu lieu, ``inf`` quand elle est impossible (dégénéré).
Aucun champ ne revendique un alignement « pixel-parfait ».
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

#: Statuts de comparabilité d'une face (EXG-IA-033).
COMPARABLE = "COMPARABLE"
NON_COMPARABLE = "NON_COMPARABLE"


@dataclass(frozen=True)
class TransformationSimilitude:
    """Similitude 2D directe : q ≈ echelle · R(rotation_rad) · p + t."""

    echelle: float
    rotation_rad: float
    tx: float
    ty: float

    @property
    def rotation_deg(self) -> float:
        return math.degrees(self.rotation_rad)

    def appliquer(self, points: np.ndarray) -> np.ndarray:
        """Applique la similitude à un tableau de points [N, 2]."""
        pts = np.asarray(points, dtype=float)
        c, s = math.cos(self.rotation_rad), math.sin(self.rotation_rad)
        r = np.array([[c, -s], [s, c]])
        return self.echelle * (pts @ r.T) + np.array([self.tx, self.ty])


@dataclass(frozen=True)
class ResultatRecalage:
    """Résultat du recalage d'une face.

    - ``score`` ∈ [0, 1], fonction strictement décroissante du résidu
      RMS normalisé (EXG-IA-032) ;
    - ``residu_rms_px`` : TOUJOURS exposé, jamais masqué (EXG-IA-031) ;
    - ``comparable`` : score ≥ seuil et cas non dégénéré, sinon la face
      est ``NON_COMPARABLE`` avec ``motif`` explicite (EXG-IA-033).
    """

    transformation: TransformationSimilitude | None
    score: float
    residu_rms_px: float
    comparable: bool
    motif: str | None
    n_points_utilises: int

    @property
    def statut(self) -> str:
        return COMPARABLE if self.comparable else NON_COMPARABLE

    def en_dict(self) -> dict[str, Any]:
        """Forme journalisable du résultat — score inclus (EXG-PHY-049)."""
        t = self.transformation
        return {
            "statut": self.statut,
            "score": float(self.score),
            "residu_rms_px": float(self.residu_rms_px),
            "comparable": bool(self.comparable),
            "motif": self.motif,
            "n_points_utilises": int(self.n_points_utilises),
            "transformation": None
            if t is None
            else {
                "echelle": float(t.echelle),
                "rotation_deg": float(t.rotation_deg),
                "tx_px": float(t.tx),
                "ty_px": float(t.ty),
            },
        }


@dataclass(frozen=True)
class Zone:
    """Zone fonctionnelle (EXG-IA-034) : identifiant + centre en pixels."""

    identifiant: str
    centre_x_px: float
    centre_y_px: float


@dataclass(frozen=True)
class PaireZones:
    """Une zone avant appariée à une zone après, distance en mm."""

    id_avant: str
    id_apres: str
    distance_mm: float


@dataclass(frozen=True)
class AppariementZones:
    """Appariement au niveau ZONE — jamais au pixel (EXG-IA-034)."""

    paires: tuple[PaireZones, ...]
    orphelines_avant: tuple[str, ...]
    orphelines_apres: tuple[str, ...]


@dataclass(frozen=True)
class Pose:
    """Pose du véhicule à l'arrêt dans R0 (§9.3) : mm et degrés."""

    x_mm: float
    y_mm: float
    lacet_deg: float

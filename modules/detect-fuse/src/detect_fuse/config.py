"""Configuration de la fusion multimodale.

TOUS les seuils des règles §26.3 vivent ici — aucun seuil en dur dans le
code de fusion. `FusionConfig` n'a AUCUNE valeur par défaut : l'appelant
fournit explicitement chaque seuil (versionné côté orchestrateur), et deux
configurations différentes doivent produire des sorties différentes
(prouvé par l'oracle).
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from detect_fuse.enums import ClasseAnomalie
from detect_fuse.modeles import _exiger_positif, _exiger_score


@dataclass(frozen=True)
class FusionConfig:
    """Seuils des règles de fusion (§26.3). Immuable, validé à la construction.

    iou_groupe : IoU minimal pour grouper deux détections de même
        classe+face (règle 1). Dans [0, 1], > 0 (0 grouperait des boîtes
        disjointes).
    plafond_mono : plafond du score en mono-modalité (règle 2,
        EXG-IA-015). Dans ]0, 1].
    seuil_rayure_fine_mm : dimension (mm) sous laquelle une
        RAYURE/ERAFLURE est « fine » et exige une vue ciblée (règle 5,
        EXG-IA-018). > 0.
    table_detectabilite : table §10 — dimension minimale détectable (mm)
        par classe (règles 6, EXG-IA-022/EXG-PHY-050). Les classes
        absentes ne sont pas contraintes par la règle 6.
    seuil_confiance : seuil DETECTED / TO_REVIEW sur le score fusionné
        (règle 7, EXG-IA-025). Dans [0, 1].
    """

    iou_groupe: float
    plafond_mono: float
    seuil_rayure_fine_mm: float
    table_detectabilite: Mapping[ClasseAnomalie, float]
    seuil_confiance: float

    def __post_init__(self) -> None:
        iou = _exiger_score(self.iou_groupe, "FusionConfig.iou_groupe")
        if iou <= 0.0:
            raise ValueError(f"FusionConfig.iou_groupe doit être > 0, reçu {iou!r}")
        object.__setattr__(self, "iou_groupe", iou)
        plafond = _exiger_score(self.plafond_mono, "FusionConfig.plafond_mono")
        if plafond <= 0.0:
            raise ValueError(
                f"FusionConfig.plafond_mono doit être > 0, reçu {plafond!r}"
            )
        object.__setattr__(self, "plafond_mono", plafond)
        object.__setattr__(
            self,
            "seuil_rayure_fine_mm",
            _exiger_positif(self.seuil_rayure_fine_mm, "FusionConfig.seuil_rayure_fine_mm"),
        )
        object.__setattr__(
            self,
            "seuil_confiance",
            _exiger_score(self.seuil_confiance, "FusionConfig.seuil_confiance"),
        )
        if not isinstance(self.table_detectabilite, Mapping):
            raise ValueError(
                "FusionConfig.table_detectabilite doit être un Mapping classe→mm, "
                f"reçu {type(self.table_detectabilite).__name__}"
            )
        table: dict[ClasseAnomalie, float] = {}
        for classe, seuil_mm in self.table_detectabilite.items():
            if not isinstance(classe, ClasseAnomalie):
                raise ValueError(
                    f"table_detectabilite : clé {classe!r} n'est pas une ClasseAnomalie"
                )
            table[classe] = _exiger_positif(
                seuil_mm, f"table_detectabilite[{classe.value}]"
            )
        object.__setattr__(self, "table_detectabilite", MappingProxyType(table))

    def __hash__(self) -> int:  # MappingProxyType n'est pas hashable
        return hash(
            (
                self.iou_groupe,
                self.plafond_mono,
                self.seuil_rayure_fine_mm,
                tuple(sorted((c.value, s) for c, s in self.table_detectabilite.items())),
                self.seuil_confiance,
            )
        )

    def __eq__(self, autre: object) -> bool:
        if not isinstance(autre, FusionConfig):
            return NotImplemented
        return (
            self.iou_groupe == autre.iou_groupe
            and self.plafond_mono == autre.plafond_mono
            and self.seuil_rayure_fine_mm == autre.seuil_rayure_fine_mm
            and dict(self.table_detectabilite) == dict(autre.table_detectabilite)
            and self.seuil_confiance == autre.seuil_confiance
        )

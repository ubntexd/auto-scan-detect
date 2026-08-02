"""registration — recalage et comparaison avant/après AUTO-SCAN DETECT (§28).

Estimation d'une similitude 2D aux moindres carrés avec écrêtage des
aberrants (EXG-IA-030), score de qualité journalisable (EXG-IA-032,
EXG-PHY-049), suspension du verdict comparatif sous le seuil
(EXG-IA-033), appariement au niveau zone (EXG-IA-034), répétabilité de
pose (EXG-PHY-048). Le résidu est toujours exposé — jamais de
revendication pixel-parfait (EXG-IA-031).
"""

from .api import comparer_zones, recaler, verifier_repetabilite
from .config import RecalageConfig
from .types import (
    COMPARABLE,
    NON_COMPARABLE,
    AppariementZones,
    PaireZones,
    Pose,
    ResultatRecalage,
    TransformationSimilitude,
    Zone,
)

__all__ = [
    "COMPARABLE",
    "NON_COMPARABLE",
    "AppariementZones",
    "PaireZones",
    "Pose",
    "RecalageConfig",
    "ResultatRecalage",
    "TransformationSimilitude",
    "Zone",
    "comparer_zones",
    "recaler",
    "verifier_repetabilite",
]

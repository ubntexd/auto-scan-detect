"""AUTO-SCAN DETECT — module verdict.

Production du verdict (§29) par table de décision pure, explicite et
versionnée (EXG-IA-041, EXG-IA-042). Stdlib uniquement, aucune E/S.
"""

from .enums import (
    ClasseAnomalie,
    FaceVehicule,
    PolitiqueDefaillance,
    StatutAnomalie,
    Verdict,
)
from .modeles import Anomalie, EntreeVerdict, EtatFace, ResultatVerdict
from .regles import VERSION_REGLES, produire_verdict

__all__ = [
    "Anomalie",
    "ClasseAnomalie",
    "EntreeVerdict",
    "EtatFace",
    "FaceVehicule",
    "PolitiqueDefaillance",
    "ResultatVerdict",
    "StatutAnomalie",
    "VERSION_REGLES",
    "Verdict",
    "produire_verdict",
]

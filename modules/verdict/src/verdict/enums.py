"""Énumérations du module verdict.

Valeurs EXACTES de `contracts/schemas/enums.schema.json` (source unique).
Seules les énumérations utiles au verdict sont reprises ici ; toute
divergence avec le contrat est une erreur (vérifiée par
tests/test_contrat_enums.py).
"""

from enum import Enum


class Verdict(str, Enum):
    """§29 — les sept verdicts possibles d'un passage."""

    CONFORME = "CONFORME"
    A_VERIFIER = "A_VERIFIER"
    NOUVEAU_LAVAGE_RECOMMANDE = "NOUVEAU_LAVAGE_RECOMMANDE"
    DEFAUT_PREEXISTANT = "DEFAUT_PREEXISTANT"
    DIFFERENCE_APRES_LAVAGE = "DIFFERENCE_APRES_LAVAGE"
    ANALYSE_IMPOSSIBLE = "ANALYSE_IMPOSSIBLE"
    DOSSIER_INCOMPLET = "DOSSIER_INCOMPLET"


class ClasseAnomalie(str, Enum):
    """§27.1 — classes d'anomalies (dont classes de rejet, EXG-IA-020)."""

    SALISSURE_ETENDUE = "SALISSURE_ETENDUE"
    SALISSURE_LOCALISEE = "SALISSURE_LOCALISEE"
    TRACE_EAU = "TRACE_EAU"
    TACHE = "TACHE"
    REFLET = "REFLET"
    OMBRE = "OMBRE"
    MARQUAGE_COMMERCIAL = "MARQUAGE_COMMERCIAL"
    RAYURE = "RAYURE"
    ERAFLURE = "ERAFLURE"
    BOSSE = "BOSSE"
    FISSURE = "FISSURE"
    PIECE_MANQUANTE = "PIECE_MANQUANTE"
    ELEMENT_DEPLACE = "ELEMENT_DEPLACE"
    DIFFERENCE_NON_CLASSEE = "DIFFERENCE_NON_CLASSEE"
    ZONE_NON_EXPLOITABLE = "ZONE_NON_EXPLOITABLE"


class StatutAnomalie(str, Enum):
    """§27.3 — cycle de vie d'une anomalie."""

    DETECTED = "DETECTED"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    TO_REVIEW = "TO_REVIEW"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    PRE_EXISTING = "PRE_EXISTING"
    POSSIBLE_NEW_DAMAGE = "POSSIBLE_NEW_DAMAGE"
    PERSISTENT_DIRT = "PERSISTENT_DIRT"
    NON_EXPLOITABLE = "NON_EXPLOITABLE"
    CLOSED = "CLOSED"


class PolitiqueDefaillance(str, Enum):
    """§22.1 — INSPECTION_FAILURE_POLICY."""

    BLOCK = "BLOCK"
    DEGRADED = "DEGRADED"
    BYPASS = "BYPASS"


class FaceVehicule(str, Enum):
    """EXG-GEN-005 — les cinq faces du véhicule."""

    AVANT = "AVANT"
    ARRIERE = "ARRIERE"
    FLANC_GAUCHE = "FLANC_GAUCHE"
    FLANC_DROIT = "FLANC_DROIT"
    SURFACES_HAUTES = "SURFACES_HAUTES"

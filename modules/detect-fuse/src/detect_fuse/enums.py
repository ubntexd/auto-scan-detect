"""Énumérations du module detect-fuse.

Valeurs EXACTES de `contracts/schemas/enums.schema.json` (source unique,
lecture seule). Seules les énumérations utiles à la fusion sont reprises ;
toute divergence avec le contrat est une erreur, vérifiée par
tests/test_contrat_enums.py.
"""

from enum import Enum


class Modalite(str, Enum):
    """Modalités d'acquisition (contrat `Modalite`)."""

    DIFFUSE_POLARISEE = "DIFFUSE_POLARISEE"
    RASANTE_GAUCHE = "RASANTE_GAUCHE"
    RASANTE_DROITE = "RASANTE_DROITE"
    STRUCTUREE_H = "STRUCTUREE_H"
    STRUCTUREE_V = "STRUCTUREE_V"
    CONTEXTE = "CONTEXTE"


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


class FaceVehicule(str, Enum):
    """EXG-GEN-005 — les cinq faces couvertes."""

    AVANT = "AVANT"
    ARRIERE = "ARRIERE"
    FLANC_GAUCHE = "FLANC_GAUCHE"
    FLANC_DROIT = "FLANC_DROIT"
    SURFACES_HAUTES = "SURFACES_HAUTES"


#: Classes de rejet (§27.1, EXG-IA-020) — jamais dans la sortie anomalies.
CLASSES_DE_REJET = frozenset(
    {
        ClasseAnomalie.REFLET,
        ClasseAnomalie.OMBRE,
        ClasseAnomalie.MARQUAGE_COMMERCIAL,
    }
)

#: Modalités de déflectométrie (lumière structurée) — seules capables de
#: confirmer une BOSSE (EXG-IA-017, table §10).
MODALITES_STRUCTUREES = frozenset({Modalite.STRUCTUREE_H, Modalite.STRUCTUREE_V})

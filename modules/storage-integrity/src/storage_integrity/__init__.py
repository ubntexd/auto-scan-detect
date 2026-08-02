"""AUTO-SCAN DETECT — module storage-integrity (vague 4, NIVEAU 1).

Chaînage d'empreintes et scellement des dossiers (EXG-TRC-003/004/005,
EXG-INF-017, EXG-BDD-011/012). Python 3.12 stdlib pur (hashlib) ; module
PUR : les octets entrent en paramètres, AUCUNE E/S fichier en production.
"""

from .chainage import (
    EMPREINTE_DOSSIER_VIDE,
    empreinte_fichier,
    sceller_dossier,
    verifier_dossier,
    verifier_fichier,
)
from .journal import journal_append, verifier_journal
from .modeles import (
    VERSION_ALGO,
    EntreeDossier,
    EntreeJournal,
    JournalAudit,
    RapportVerification,
    Sceau,
    valider_empreinte,
)

__all__ = [
    "EMPREINTE_DOSSIER_VIDE",
    "EntreeDossier",
    "EntreeJournal",
    "JournalAudit",
    "RapportVerification",
    "Sceau",
    "VERSION_ALGO",
    "empreinte_fichier",
    "journal_append",
    "sceller_dossier",
    "valider_empreinte",
    "verifier_dossier",
    "verifier_fichier",
    "verifier_journal",
]

"""Fabriques d'entrées pour l'oracle du module storage-integrity."""

import dataclasses
import hashlib

from storage_integrity import EntreeDossier, JournalAudit, journal_append


def entree(i: int = 0, **surcharges) -> EntreeDossier:
    """Entrée de dossier nominale numérotée, surchargée champ par champ."""
    base = dict(
        chemin_logique=f"dossier/piece_{i:03d}.jpg",
        sha256=hashlib.sha256(f"contenu-{i}".encode()).hexdigest(),
        taille=1000 + i,
        horodatage=f"2026-08-02T10:{i % 60:02d}:00Z",
    )
    base.update(surcharges)
    return EntreeDossier(**base)


def dossier(n: int) -> list[EntreeDossier]:
    """Dossier nominal de n entrées distinctes."""
    return [entree(i) for i in range(n)]


def journal_de(n: int) -> JournalAudit:
    """Journal nominal issu de n appends successifs."""
    journal = JournalAudit()
    for i in range(n):
        journal = journal_append(journal, f"evenement-{i:03d}")
    return journal


def falsifier_entree_journal(journal: JournalAudit, index: int, evenement: str) -> JournalAudit:
    """Reconstruit un journal dont l'entrée `index` a été falsifiée."""
    entrees = list(journal.entrees)
    entrees[index] = dataclasses.replace(entrees[index], evenement=evenement)
    return JournalAudit(entrees=tuple(entrees), version_algo=journal.version_algo)

"""Journal d'audit append-only en logique pure (EXG-TRC-004).

``journal_append`` retourne un NOUVEAU journal : l'existant n'est jamais
modifié. Chaque entrée est scellée par chaînage :
    h₀ = H(evt₀)
    hᵢ = H(hᵢ₋₁ ‖ H(evtᵢ))
Toute falsification d'une entrée existante casse le chaînage à partir de
son index, où ``verifier_journal`` la localise.
"""

from __future__ import annotations

import hashlib

from .modeles import (
    VERSION_ALGO,
    EntreeJournal,
    JournalAudit,
    RapportVerification,
)

__all__ = ["journal_append", "verifier_journal"]


def _empreinte_evenement(evenement: str) -> bytes:
    """H(evtᵢ) : condensat SHA-256 (octets) de l'événement encodé UTF-8."""
    return hashlib.sha256(evenement.encode("utf-8")).digest()


def _empreinte_suivante(precedente_hex: str | None, evenement: str) -> str:
    if precedente_hex is None:
        return _empreinte_evenement(evenement).hex()
    return hashlib.sha256(
        bytes.fromhex(precedente_hex) + _empreinte_evenement(evenement)
    ).hexdigest()


def journal_append(journal: JournalAudit, evenement: str) -> JournalAudit:
    """Ajoute un événement en fin de journal et retourne un NOUVEAU journal.

    Le journal fourni n'est jamais modifié (append-only, EXG-TRC-004).
    """
    if not isinstance(journal, JournalAudit):
        raise ValueError(f"journal invalide : {type(journal).__name__}")
    if journal.version_algo != VERSION_ALGO:
        raise ValueError(
            f"version d'algorithme non prise en charge : {journal.version_algo!r}"
        )
    if not isinstance(evenement, str):
        raise ValueError(f"evenement doit être une chaîne : {type(evenement).__name__}")

    precedente = journal.entrees[-1].empreinte if journal.entrees else None
    nouvelle = EntreeJournal(
        index=len(journal.entrees),
        evenement=evenement,
        empreinte=_empreinte_suivante(precedente, evenement),
    )
    return JournalAudit(
        entrees=journal.entrees + (nouvelle,),
        version_algo=journal.version_algo,
    )


def verifier_journal(journal: JournalAudit) -> RapportVerification:
    """Rejoue le chaînage complet et localise la première entrée falsifiée.

    Une modification de l'entrée i (événement ou empreinte) fait échouer
    la vérification à l'index i exactement (EXG-TRC-004, EXG-TRC-005).
    """
    if not isinstance(journal, JournalAudit):
        raise ValueError(f"journal invalide : {type(journal).__name__}")
    if journal.version_algo != VERSION_ALGO:
        raise ValueError(
            f"version d'algorithme non prise en charge : {journal.version_algo!r}"
        )

    precedente: str | None = None
    for index, entree in enumerate(journal.entrees):
        attendue = _empreinte_suivante(precedente, entree.evenement)
        if entree.empreinte != attendue:
            return RapportVerification(
                valide=False,
                index_divergence=index,
                chemin_divergence=None,
                motif="entree_journal_falsifiee",
            )
        precedente = entree.empreinte
    return RapportVerification(valide=True)

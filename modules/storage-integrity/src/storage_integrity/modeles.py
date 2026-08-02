"""Structures gelées du module storage-integrity.

Toutes les structures sont immuables (dataclasses ``frozen=True``) :
le scellement ne mute jamais les entrées (EXG-BDD-011) et le journal
d'audit est append-only par construction (EXG-TRC-004).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

#: Motif strict d'une empreinte SHA-256 hexadécimale minuscule.
MOTIF_SHA256 = re.compile(r"^[a-f0-9]{64}$")

#: Version de l'algorithme de chaînage portée par chaque Sceau (EXG-TRC-003).
VERSION_ALGO = "sha256-chaine-v1"


def valider_empreinte(empreinte: str) -> str:
    """Valide strictement une empreinte SHA-256 hex minuscule (64 caractères).

    Lève ``ValueError`` pour tout écart (type, longueur, casse, alphabet).
    """
    if not isinstance(empreinte, str) or not MOTIF_SHA256.match(empreinte):
        raise ValueError(
            f"empreinte invalide (attendu ^[a-f0-9]{{64}}$) : {empreinte!r}"
        )
    return empreinte


@dataclass(frozen=True, slots=True)
class EntreeDossier:
    """Entrée d'un dossier scellé : (chemin_logique, sha256, taille, horodatage)."""

    chemin_logique: str
    sha256: str
    taille: int
    horodatage: str

    def __post_init__(self) -> None:
        if not isinstance(self.chemin_logique, str) or not self.chemin_logique:
            raise ValueError("chemin_logique doit être une chaîne non vide")
        valider_empreinte(self.sha256)
        if not isinstance(self.taille, int) or isinstance(self.taille, bool) or self.taille < 0:
            raise ValueError(f"taille doit être un entier >= 0 : {self.taille!r}")
        if not isinstance(self.horodatage, str) or not self.horodatage:
            raise ValueError("horodatage doit être une chaîne non vide")


@dataclass(frozen=True, slots=True)
class Sceau:
    """Sceau d'un dossier : empreinte finale du chaînage + n + version_algo.

    ``empreintes_chainees`` porte les empreintes intermédiaires h₀..hₙ₋₁,
    nécessaires à la contre-expertise (localisation exacte de la première
    divergence, EXG-TRC-005). ``empreinte`` est la dernière d'entre elles.
    """

    empreinte: str
    nombre_entrees: int
    version_algo: str
    empreintes_chainees: tuple[str, ...] = field(default=())

    def __post_init__(self) -> None:
        valider_empreinte(self.empreinte)
        if (
            not isinstance(self.nombre_entrees, int)
            or isinstance(self.nombre_entrees, bool)
            or self.nombre_entrees < 0
        ):
            raise ValueError(f"nombre_entrees doit être un entier >= 0 : {self.nombre_entrees!r}")
        if not isinstance(self.version_algo, str) or not self.version_algo:
            raise ValueError("version_algo doit être une chaîne non vide")
        if len(self.empreintes_chainees) != self.nombre_entrees:
            raise ValueError(
                "empreintes_chainees doit compter exactement nombre_entrees empreintes"
            )
        for e in self.empreintes_chainees:
            valider_empreinte(e)
        if self.nombre_entrees > 0 and self.empreintes_chainees[-1] != self.empreinte:
            raise ValueError("empreinte doit être la dernière empreinte chaînée")


@dataclass(frozen=True, slots=True)
class RapportVerification:
    """Résultat d'une vérification : conforme, ou première divergence localisée.

    - ``valide`` : True si et seulement si aucune divergence (EXG-INF-017).
    - ``index_divergence`` / ``chemin_divergence`` : localisation PRÉCISE de
      la première divergence (EXG-TRC-005) ; None si valide.
    - ``motif`` : cause lisible de la divergence ; None si valide.
    """

    valide: bool
    index_divergence: int | None = None
    chemin_divergence: str | None = None
    motif: str | None = None

    def __post_init__(self) -> None:
        if self.valide and (
            self.index_divergence is not None
            or self.chemin_divergence is not None
            or self.motif is not None
        ):
            raise ValueError("un rapport valide ne porte aucune divergence")
        if not self.valide and self.motif is None:
            raise ValueError("un rapport invalide doit porter un motif")


@dataclass(frozen=True, slots=True)
class EntreeJournal:
    """Entrée scellée du journal d'audit : événement + empreinte chaînée."""

    index: int
    evenement: str
    empreinte: str

    def __post_init__(self) -> None:
        if not isinstance(self.index, int) or isinstance(self.index, bool) or self.index < 0:
            raise ValueError(f"index doit être un entier >= 0 : {self.index!r}")
        if not isinstance(self.evenement, str):
            raise ValueError("evenement doit être une chaîne")
        valider_empreinte(self.empreinte)


@dataclass(frozen=True, slots=True)
class JournalAudit:
    """Journal d'audit immuable, chaîné, append-only (EXG-TRC-004).

    ``journal_append`` retourne un NOUVEAU journal ; l'existant n'est
    jamais modifié. Toute falsification d'une entrée existante casse le
    chaînage et est localisée par ``verifier_journal``.
    """

    entrees: tuple[EntreeJournal, ...] = field(default=())
    version_algo: str = VERSION_ALGO

    def __post_init__(self) -> None:
        if not isinstance(self.entrees, tuple):
            raise ValueError("entrees doit être un tuple (journal immuable)")
        for attendu, entree in enumerate(self.entrees):
            if entree.index != attendu:
                raise ValueError(
                    f"indices du journal non contigus : {entree.index} au rang {attendu}"
                )
        if not isinstance(self.version_algo, str) or not self.version_algo:
            raise ValueError("version_algo doit être une chaîne non vide")

    def __len__(self) -> int:
        return len(self.entrees)

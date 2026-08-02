"""Empreintes, chaînage et scellement — logique pure, zéro E/S.

Chaînage (EXG-TRC-003) :
    h₀ = H(entrée₀)
    hᵢ = H(hᵢ₋₁ ‖ H(entréeᵢ))
où H = SHA-256 et l'entrée est sérialisée sous forme canonique
(champs préfixés par leur longueur : insensible à la représentation).
"""

from __future__ import annotations

import hashlib
from collections.abc import Sequence

from .modeles import (
    VERSION_ALGO,
    EntreeDossier,
    RapportVerification,
    Sceau,
    valider_empreinte,
)

__all__ = [
    "empreinte_fichier",
    "verifier_fichier",
    "sceller_dossier",
    "verifier_dossier",
]


def empreinte_fichier(donnees: bytes) -> str:
    """SHA-256 hexadécimal minuscule des octets fournis (aucune E/S)."""
    if not isinstance(donnees, (bytes, bytearray, memoryview)):
        raise ValueError(f"donnees doit être des octets : {type(donnees).__name__}")
    return hashlib.sha256(bytes(donnees)).hexdigest()


def verifier_fichier(donnees: bytes, empreinte_annoncee: str) -> bool:
    """Compare l'empreinte réelle des octets à l'empreinte annoncée.

    L'empreinte annoncée est validée strictement (^[a-f0-9]{64}$ sinon
    ``ValueError``) : une empreinte malformée est une erreur d'appel,
    pas une divergence d'intégrité.
    """
    valider_empreinte(empreinte_annoncee)
    return empreinte_fichier(donnees) == empreinte_annoncee


def _champ(octets: bytes) -> bytes:
    """Encodage canonique d'un champ : longueur sur 8 octets gros-boutiste, puis contenu."""
    return len(octets).to_bytes(8, "big") + octets


def _encoder_entree(entree: EntreeDossier) -> bytes:
    """Sérialisation canonique et non ambiguë d'une entrée de dossier."""
    return (
        _champ(entree.chemin_logique.encode("utf-8"))
        + _champ(entree.sha256.encode("ascii"))
        + _champ(str(entree.taille).encode("ascii"))
        + _champ(entree.horodatage.encode("utf-8"))
    )


def _empreinte_entree(entree: EntreeDossier) -> bytes:
    """H(entréeᵢ) : condensat SHA-256 (octets) de l'entrée canonique."""
    return hashlib.sha256(_encoder_entree(entree)).digest()


def _chainer(entrees: Sequence[EntreeDossier]) -> list[str]:
    """Empreintes chaînées h₀..hₙ₋₁ (hexadécimales)."""
    chaine: list[str] = []
    precedent: bytes = b""
    for entree in entrees:
        if not isinstance(entree, EntreeDossier):
            raise ValueError(f"entrée invalide : {type(entree).__name__}")
        if chaine:
            condensat = hashlib.sha256(precedent + _empreinte_entree(entree)).digest()
        else:
            condensat = _empreinte_entree(entree)
        chaine.append(condensat.hex())
        precedent = condensat
    return chaine


#: Empreinte d'un dossier vide (n = 0) : SHA-256 de la chaîne vide.
EMPREINTE_DOSSIER_VIDE = hashlib.sha256(b"").hexdigest()


def sceller_dossier(entrees: Sequence[EntreeDossier]) -> Sceau:
    """Scelle un dossier : chaînage ordonné des entrées, sans les muter (EXG-BDD-011).

    Le Sceau porte l'empreinte finale, n et version_algo (EXG-TRC-003),
    ainsi que les empreintes intermédiaires pour la contre-expertise.
    """
    chaine = tuple(_chainer(entrees))
    empreinte_finale = chaine[-1] if chaine else EMPREINTE_DOSSIER_VIDE
    return Sceau(
        empreinte=empreinte_finale,
        nombre_entrees=len(chaine),
        version_algo=VERSION_ALGO,
        empreintes_chainees=chaine,
    )


def verifier_dossier(
    entrees: Sequence[EntreeDossier], sceau: Sceau
) -> RapportVerification:
    """Rejoue le chaînage et localise PRÉCISÉMENT la première divergence.

    Outil de contre-expertise EXG-TRC-005 ; parcours de vérification
    périodique rejouable (EXG-BDD-012). Toute divergence est signalée
    (EXG-INF-017) avec index et chemin.
    """
    if not isinstance(sceau, Sceau):
        raise ValueError(f"sceau invalide : {type(sceau).__name__}")
    if sceau.version_algo != VERSION_ALGO:
        raise ValueError(
            f"version d'algorithme non prise en charge : {sceau.version_algo!r}"
        )

    chaine = _chainer(entrees)

    # Première divergence sur le préfixe commun (altération ou permutation).
    for index, (calculee, attendue) in enumerate(
        zip(chaine, sceau.empreintes_chainees)
    ):
        if calculee != attendue:
            return RapportVerification(
                valide=False,
                index_divergence=index,
                chemin_divergence=entrees[index].chemin_logique,
                motif="empreinte_chainee_divergente",
            )

    # Préfixe conforme mais cardinalités différentes : suppression / ajout.
    if len(chaine) < sceau.nombre_entrees:
        return RapportVerification(
            valide=False,
            index_divergence=len(chaine),
            chemin_divergence=None,
            motif="entree_manquante",
        )
    if len(chaine) > sceau.nombre_entrees:
        index = sceau.nombre_entrees
        return RapportVerification(
            valide=False,
            index_divergence=index,
            chemin_divergence=entrees[index].chemin_logique,
            motif="entree_surnumeraire",
        )

    # Défense en profondeur : l'empreinte finale du sceau fait foi.
    finale = chaine[-1] if chaine else EMPREINTE_DOSSIER_VIDE
    if finale != sceau.empreinte:
        return RapportVerification(
            valide=False,
            index_divergence=max(len(chaine) - 1, 0),
            chemin_divergence=entrees[-1].chemin_logique if entrees else None,
            motif="empreinte_finale_divergente",
        )

    return RapportVerification(valide=True)

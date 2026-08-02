"""Générateur ZIP (§3.1) : arborescence stable + manifest sha256.

Arborescence ::

    rapport.json      -- le JSON canonique (mentions incluses)
    MENTIONS.txt      -- les mentions obligatoires en clair (EXG-TRC-010)
    pieces/<nom>      -- les pièces jointes fournies par l'appelant
    manifest.json     -- liste {chemin, sha256, taille} de TOUS les autres
                         fichiers, triée par chemin

Le ZIP est déterministe : entrées triées, horodatage d'archive figé
(1980-01-01) — l'horodatage de génération éventuel est un PARAMÈTRE,
consigné dans le manifest, jamais dans rapport.json.
"""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from typing import Mapping

from .mentions import mentions_obligatoires
from .modeles import DonneesRapport, valider_generation
from .rapport_json import generer_json

#: Noms réservés à la racine de l'archive.
NOM_RAPPORT = "rapport.json"
NOM_MANIFEST = "manifest.json"
NOM_MENTIONS = "MENTIONS.txt"
DOSSIER_PIECES = "pieces"

#: Horodatage d'archive figé (déterminisme du conteneur ZIP).
_DATE_FIGEE = (1980, 1, 1, 0, 0, 0)


def _valider_nom_piece(nom: object) -> str:
    if not isinstance(nom, str) or not nom:
        raise ValueError(f"nom de pièce invalide (chaîne non vide attendue) : {nom!r}")
    if "\\" in nom or nom.startswith("/"):
        raise ValueError(f"nom de pièce invalide (séparateur '/' relatif attendu) : {nom!r}")
    segments = nom.split("/")
    if any(seg in ("", ".", "..") for seg in segments):
        raise ValueError(f"nom de pièce invalide (segment vide, '.' ou '..') : {nom!r}")
    return nom


def _ecrire(zf: zipfile.ZipFile, chemin: str, donnees: bytes) -> None:
    info = zipfile.ZipInfo(chemin, date_time=_DATE_FIGEE)
    info.external_attr = 0o644 << 16
    zf.writestr(info, donnees, compress_type=zipfile.ZIP_DEFLATED)


def generer_zip(
    dossier: DonneesRapport,
    pieces: Mapping[str, bytes],
    horodatage_generation: str | None = None,
) -> bytes:
    """Archive ZIP du rapport : rapport.json + mentions + pièces + manifest
    sha256 (vérifiable a posteriori, EXG-TRC-006)."""
    valider_generation(dossier)
    if not isinstance(pieces, Mapping):
        raise ValueError(f"pieces doit être un mapping nom -> bytes : {type(pieces).__name__}")

    fichiers: dict[str, bytes] = {NOM_RAPPORT: generer_json(dossier)}
    fichiers[NOM_MENTIONS] = (
        "\n".join(mentions_obligatoires(dossier)) + "\n"
    ).encode("utf-8")
    for nom, donnees in pieces.items():
        _valider_nom_piece(nom)
        if not isinstance(donnees, (bytes, bytearray)):
            raise ValueError(f"pièce {nom!r} : bytes attendus, reçu {type(donnees).__name__}")
        fichiers[f"{DOSSIER_PIECES}/{nom}"] = bytes(donnees)

    manifest = {
        "algorithme": "sha256",
        "horodatage_generation": horodatage_generation,
        "fichiers": [
            {
                "chemin": chemin,
                "sha256": hashlib.sha256(fichiers[chemin]).hexdigest(),
                "taille": len(fichiers[chemin]),
            }
            for chemin in sorted(fichiers)
        ],
    }
    manifest_octets = json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")

    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as zf:
        for chemin in sorted(fichiers):
            _ecrire(zf, chemin, fichiers[chemin])
        _ecrire(zf, NOM_MANIFEST, manifest_octets)
    return tampon.getvalue()

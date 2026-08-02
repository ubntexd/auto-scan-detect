"""Fabriques et outils d'oracle du module report.

``extraire_texte_pdf`` est l'outil de contre-lecture du PDF (oracle §3) :
il décode les chaînes littérales des flux de contenu NON compressés
(pageCompression=0) — opérateurs Tj/TJ, échappements \\ooo et \\c —
en WinAnsi (cp1252), l'encodage des polices standard de reportlab.
"""

from __future__ import annotations

import re

from report import AnomalieRapport, DonneesRapport

EMPREINTE_VALIDE = "ab" * 32

TABLE_10 = {
    "BOSSE": 20.0,
    "RAYURE": 0.5,
    "TACHE": 5.0,
}

ANOMALIES = (
    AnomalieRapport(
        classe="RAYURE",
        statut="PRE_EXISTING",
        face="FLANC_DROIT",
        confiance=0.91,
        dimension_mm=12.0,
    ),
    AnomalieRapport(
        classe="TACHE",
        statut="TO_REVIEW",
        face="AVANT",
        confiance=0.42,
    ),
)


def dossier_nominal(**surcharges) -> DonneesRapport:
    """Dossier complet, scellé et certifié — surchargable champ par champ."""
    base = dict(
        dossier_id="dossier-0001",
        verdict="DEFAUT_PREEXISTANT",
        version_regles="1.1.0",
        certifie=True,
        complet=True,
        modes_degrades=(),
        anomalies=ANOMALIES,
        zones_non_exploitables=(),
        faces_non_comparables=(),
        statut_qc_avant="VALIDE",
        statut_qc_apres="VALIDE",
        table_detectabilite=TABLE_10,
        empreinte_sceau=EMPREINTE_VALIDE,
        revue_humaine_requise=False,
        plaque="1234 AB 01",
    )
    base.update(surcharges)
    return DonneesRapport(**base)


def dossier_degrade(**surcharges) -> DonneesRapport:
    """Dossier en mode dégradé : non certifié, non scellé (EXG-CYC-023)."""
    base = dict(
        certifie=False,
        modes_degrades=("ECLAIRAGE_RASANT_HS",),
        zones_non_exploitables=("SURFACES_HAUTES",),
        faces_non_comparables=("SURFACES_HAUTES",),
        empreinte_sceau=None,
        revue_humaine_requise=True,
        verdict="A_VERIFIER",
    )
    base.update(surcharges)
    return dossier_nominal(**base)


# ---------------------------------------------------------------------------
# Extraction de texte PDF (flux non compressés)
# ---------------------------------------------------------------------------

_CHAINE_LITTERALE = re.compile(rb"\((?:\\.|[^\\()])*\)")
_ECHAPPEMENTS = {
    b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f",
    b"(": b"(", b")": b")", b"\\": b"\\",
}


def _decoder_chaine(brut: bytes) -> bytes:
    corps = brut[1:-1]
    sortie = bytearray()
    i = 0
    while i < len(corps):
        c = corps[i : i + 1]
        if c == b"\\":
            suite = corps[i + 1 : i + 4]
            octal = b""
            for j in range(len(suite)):
                if suite[j : j + 1] in b"01234567":
                    octal += suite[j : j + 1]
                else:
                    break
            if octal:
                sortie.append(int(octal, 8) & 0xFF)
                i += 1 + len(octal)
                continue
            rempl = _ECHAPPEMENTS.get(corps[i + 1 : i + 2])
            if rempl is not None:
                sortie += rempl
                i += 2
                continue
            i += 1
            continue
        sortie += c
        i += 1
    return bytes(sortie)


def extraire_texte_pdf(pdf: bytes) -> str:
    """Toutes les chaînes littérales du PDF, décodées WinAnsi, jointes par
    des espaces (suffisant pour contrôler la présence des mentions)."""
    morceaux = [
        _decoder_chaine(m).decode("cp1252", errors="replace")
        for m in _CHAINE_LITTERALE.findall(pdf)
    ]
    return " ".join(morceaux)


def normaliser(texte: str) -> str:
    """Espaces normalisés : rend la comparaison insensible aux retours à la
    ligne introduits par la mise en page du PDF."""
    return " ".join(texte.split())

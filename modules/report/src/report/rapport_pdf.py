"""Générateur PDF simple mais lisible (§3.1).

Titre, identité du dossier, verdict (avec version des règles), tableau des
anomalies avec score de confiance affiché (EXG-GEN-010), puis le bloc des
mentions obligatoires (EXG-TRC-010 / EXG-PHY-051 / EXG-TRC-006) — dont la
mention visible « rapport non certifié — mode <X> » (EXG-CYC-023).

Flux de contenu non compressé (pageCompression=0) : le texte du PDF reste
extractible par un outil tiers pour contrôle des mentions (oracle §3).
"""

from __future__ import annotations

import io
import textwrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas as pdf_canvas

from .mentions import mentions_obligatoires
from .modeles import DonneesRapport, valider_generation

_LARGEUR, _HAUTEUR = A4
_MARGE = 20 * 2.834  # 20 mm en points
_INTERLIGNE = 14.0
_LARGEUR_LIGNE = 96  # caractères par ligne en corps 9


class _Page:
    """Curseur vertical avec saut de page automatique."""

    def __init__(self, canv: pdf_canvas.Canvas) -> None:
        self.canv = canv
        self.y = _HAUTEUR - _MARGE

    def ligne(self, texte: str, police: str = "Helvetica", taille: float = 10.0) -> None:
        if self.y < _MARGE + _INTERLIGNE:
            self.canv.showPage()
            self.y = _HAUTEUR - _MARGE
        self.canv.setFont(police, taille)
        self.canv.drawString(_MARGE, self.y, texte)
        self.y -= _INTERLIGNE

    def paragraphe(self, texte: str, police: str = "Helvetica", taille: float = 9.0) -> None:
        for morceau in textwrap.wrap(texte, _LARGEUR_LIGNE) or [""]:
            self.ligne(morceau, police, taille)

    def saut(self, hauteur: float = _INTERLIGNE / 2) -> None:
        self.y -= hauteur


def generer_pdf(
    dossier: DonneesRapport, horodatage_generation: str | None = None
) -> bytes:
    """Rapport PDF du passage. L'horodatage de génération est un paramètre
    (jamais inventé par le module) et n'apparaît que s'il est fourni."""
    valider_generation(dossier)
    tampon = io.BytesIO()
    canv = pdf_canvas.Canvas(tampon, pagesize=A4, pageCompression=0)
    canv.setTitle(f"AUTO-SCAN DETECT — rapport {dossier.dossier_id}")
    page = _Page(canv)

    page.ligne("AUTO-SCAN DETECT — Rapport de passage", "Helvetica-Bold", 16)
    page.saut()
    page.ligne(f"Dossier : {dossier.dossier_id}")
    if dossier.plaque is not None:
        page.ligne(f"Plaque : {dossier.plaque}")
    if horodatage_generation is not None:
        page.ligne(f"Généré le : {horodatage_generation}")
    page.ligne(
        f"Contrôle qualité images — avant : {dossier.statut_qc_avant} ; "
        f"après : {dossier.statut_qc_apres}"
    )
    page.saut()

    page.ligne(
        f"VERDICT : {dossier.verdict} (règles {dossier.version_regles})",
        "Helvetica-Bold",
        13,
    )
    if dossier.revue_humaine_requise:
        page.ligne("Revue humaine requise avant toute communication au client.")
    if not dossier.certifie:
        # EXG-CYC-023 : mention VISIBLE, en tête de rapport, avant le détail.
        page.ligne(mentions_obligatoires(dossier)[-1], "Helvetica-Bold", 12)
    page.saut()

    page.ligne(
        f"Anomalies constatées ({len(dossier.anomalies)}) — scores de confiance affichés :",
        "Helvetica-Bold",
        11,
    )
    if dossier.anomalies:
        page.ligne("classe | statut | face | confiance | dimension", "Helvetica-Oblique", 9)
        for a in dossier.anomalies:
            dim = f"{a.dimension_mm} mm" if a.dimension_mm is not None else "n/d"
            page.ligne(
                f"{a.classe} | {a.statut} | {a.face} | "
                f"confiance {a.confiance:.2f} | {dim}",
                "Helvetica",
                9,
            )
    else:
        page.ligne("Aucune anomalie constatée.", "Helvetica", 9)
    page.saut()

    page.ligne("MENTIONS OBLIGATOIRES", "Helvetica-Bold", 11)
    for mention in mentions_obligatoires(dossier):
        page.paragraphe(mention)
        page.saut(4)

    canv.showPage()
    canv.save()
    return tampon.getvalue()

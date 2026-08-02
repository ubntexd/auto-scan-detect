"""Générateur JSON canonique (§3.1).

Mêmes données -> mêmes octets : clés triées, séparateurs compacts, UTF-8,
et AUCUN horodatage de génération dans le contenu (s'il faut dater la
génération, l'appelant le fait HORS du contenu canonique — paramètre des
générateurs ZIP / PDF).
"""

from __future__ import annotations

import json

from .mentions import mentions_obligatoires
from .modeles import DonneesRapport, valider_generation

#: Identité et version du format canonique.
FORMAT_RAPPORT = "auto-scan-detect/rapport"
VERSION_FORMAT = "1.0.0"


def contenu_rapport(dossier: DonneesRapport) -> dict:
    """Le contenu du rapport (structure Python), sans horodatage de
    génération. Les scores de confiance sont affichés pour CHAQUE anomalie
    (EXG-GEN-010)."""
    return {
        "format": FORMAT_RAPPORT,
        "version_format": VERSION_FORMAT,
        "dossier": {
            "id": dossier.dossier_id,
            "plaque": dossier.plaque,
            "complet": dossier.complet,
            "statut_qc_avant": dossier.statut_qc_avant,
            "statut_qc_apres": dossier.statut_qc_apres,
            "modes_degrades": list(dossier.modes_degrades),
            "zones_non_exploitables": list(dossier.zones_non_exploitables),
            "faces_non_comparables": list(dossier.faces_non_comparables),
        },
        "verdict": {
            "verdict": dossier.verdict,
            "version_regles": dossier.version_regles,
            "certifie": dossier.certifie,
            "revue_humaine_requise": dossier.revue_humaine_requise,
        },
        "anomalies": [
            {
                "classe": a.classe,
                "statut": a.statut,
                "face": a.face,
                "confiance": a.confiance,
                "dimension_mm": a.dimension_mm,
            }
            for a in dossier.anomalies
        ],
        "seuils_detectabilite_mm": dict(dossier.table_detectabilite),
        "integrite": {
            "empreinte_sceau": dossier.empreinte_sceau,
            "algorithme": "sha256-chaine-v1" if dossier.empreinte_sceau else None,
        },
        "mentions": list(mentions_obligatoires(dossier)),
    }


def generer_json(dossier: DonneesRapport) -> bytes:
    """Rapport JSON canonique : reproductible bit à bit."""
    valider_generation(dossier)
    texte = json.dumps(
        contenu_rapport(dossier),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return texte.encode("utf-8")

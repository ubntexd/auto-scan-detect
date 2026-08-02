"""Mentions obligatoires, communes aux TROIS formats de rapport.

EXG-TRC-010 : le rapport indique explicitement sa nature de constat
technique, les seuils de détectabilité applicables (table §10, EXG-PHY-051),
les modes dégradés éventuels, les zones non exploitables et la mention de
non-substitution à une expertise (§2.1). EXG-TRC-006 : il porte la
référence d'intégrité. EXG-CYC-023 : un dossier non certifié porte la
mention visible « rapport non certifié — mode <X> ».

Une source UNIQUE (``mentions_obligatoires``) alimente les trois
générateurs : aucune mention ne peut diverger entre formats.
"""

from __future__ import annotations

from .modeles import DonneesRapport

#: §2.1 — limitation contractuelle obligatoire sur TOUT rapport produit.
MENTION_CONSTAT = (
    "Constat technique — ne constitue ni expertise automobile, "
    "ni expertise judiciaire, ni décision d'assurance."
)

#: Préfixe de la mention EXG-CYC-023 (dossier non certifié).
PREFIXE_NON_CERTIFIE = "RAPPORT NON CERTIFIÉ — mode"


def mode_non_certification(dossier: DonneesRapport) -> str:
    """Le « mode <X> » de la mention EXG-CYC-023."""
    if dossier.modes_degrades:
        return ", ".join(dossier.modes_degrades)
    if not dossier.complet:
        return "DOSSIER_INCOMPLET"
    return "NON_NOMINAL"


def mention_seuils(dossier: DonneesRapport) -> str:
    """Seuils de détectabilité applicables (table §10, EXG-PHY-051)."""
    seuils = " ; ".join(
        f"{classe} : >= {dossier.table_detectabilite[classe]} mm"
        for classe in sorted(dossier.table_detectabilite)
    )
    return (
        "Seuils de détectabilité applicables (table §10) : "
        f"{seuils}. Aucun défaut sous ces seuils ne fait l'objet d'un "
        "engagement de détection (EXG-PHY-050)."
    )


def mention_integrite(dossier: DonneesRapport) -> str:
    """Référence d'intégrité du dossier (EXG-TRC-006)."""
    if dossier.empreinte_sceau is None:
        return (
            "Référence d'intégrité : ABSENTE — dossier non scellé, "
            "vérification d'intégrité impossible."
        )
    return (
        "Référence d'intégrité du dossier (empreinte du sceau, sha256 chaîné) : "
        f"{dossier.empreinte_sceau}"
    )


def mentions_obligatoires(dossier: DonneesRapport) -> tuple[str, ...]:
    """Les mentions EXG-TRC-010 / EXG-PHY-051 / EXG-TRC-006 / EXG-CYC-023,
    dans un ordre stable, identiques dans les trois formats."""
    modes = ", ".join(dossier.modes_degrades) if dossier.modes_degrades else "aucun"
    zones = (
        ", ".join(dossier.zones_non_exploitables)
        if dossier.zones_non_exploitables
        else "aucune"
    )
    mentions = [
        MENTION_CONSTAT,
        mention_seuils(dossier),
        f"Modes dégradés : {modes}.",
        f"Zones non exploitables : {zones}.",
        mention_integrite(dossier),
    ]
    if not dossier.certifie:
        mentions.append(f"{PREFIXE_NON_CERTIFIE} {mode_non_certification(dossier)}.")
    return tuple(mentions)

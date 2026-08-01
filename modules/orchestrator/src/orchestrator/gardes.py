"""Gardes évaluées par l'appelant.

Le module ne lit JAMAIS `time`/`datetime` ni aucun compteur : horloge et
compteurs d'essais sont fournis ici, déjà évalués (contrat §2 de la MISSION).
"""

from __future__ import annotations

from dataclasses import dataclass

from .enums import PolitiqueDefaillance


@dataclass(frozen=True)
class Gardes:
    """Photographie des conditions au moment de l'événement.

    `horodatage` est fourni par l'appelant (EXG-CYC-002), reporté tel quel
    dans l'enregistrement de transition, et OBLIGATOIRE (pas de défaut
    silencieux — audit tour 2).

    Les issues d'autotest (nominal / non critique KO / critique KO) sont
    portées par l'événement lui-même (autotest_ok/partiel/ko, cf.
    QUESTIONS.md Q6) : aucune garde d'autotest ici.
    """

    horodatage: str

    # entrée de cycle
    aucun_cycle_en_cours: bool = True
    un_seul_vehicule: bool = True

    # compteurs d'essais (déjà effectués), fournis par l'appelant
    essais_positionnement: int = 0
    essais_stabilite: int = 0
    essais_qualite: int = 0

    # EXG-CYC-020 — les 6 conditions d'autorisation de lavage
    dossier_avant_existe: bool = True
    vues_obligatoires_valides: bool = True
    integrite_fichiers_confirmee: bool = True
    aucune_erreur_critique_active: bool = True
    vehicule_hors_zone_scan: bool = True
    systeme_lavage_pret: bool = True

    # EXG-CYC-021 — paramètre de site
    politique: PolitiqueDefaillance = PolitiqueDefaillance.BLOCK

    # maintenance / sécurité
    aucun_cycle_actif: bool = True
    acquittement_operateur: bool = True

    # retour du véhicule / dossier
    dossier_avant_trouve: bool = True
    delai_apres_timeout_depasse: bool = True

    # comparaison / complétude du pipeline (EXG-CYC-031, EXG-GEN-011)
    score_recalage_suffisant: bool = True
    dossier_complet: bool = True


def conditions_lavage_reunies(g: Gardes) -> bool:
    """EXG-CYC-020 — le lavage n'est autorisé que si les 6 conditions sont
    réunies : dossier avant existant, vues obligatoires présentes et valides,
    intégrité des fichiers confirmée, aucune erreur critique active, véhicule
    hors de la zone de scan, système de lavage prêt."""
    return (
        g.dossier_avant_existe
        and g.vues_obligatoires_valides
        and g.integrite_fichiers_confirmee
        and g.aucune_erreur_critique_active
        and g.vehicule_hors_zone_scan
        and g.systeme_lavage_pret
    )

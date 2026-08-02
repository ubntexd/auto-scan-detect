"""API publique du module qc (§24) — trois fonctions pures.

Exécutées AVANT toute analyse IA (EXG-QLT-001 / EXG-GEN-007) : aucune
dépendance vers un module de détection, numpy uniquement, aucune E/S.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import Any

import numpy as np

from . import controles
from .config import QcConfig
from .statuts import SEVERITE, StatutVue, pire_statut
from .types import MetaVue, ResultatQc, ResultatSequence, StatutDossier


def controler_vue(
    image: np.ndarray | None, meta: MetaVue, config: QcConfig
) -> ResultatQc:
    """Contrôle qualité d'une vue : exécute tous les contrôles applicables.

    Chaque contrôle exécuté laisse sa mesure dans `controles`, même quand
    il passe (EXG-QLT-012). Le statut final est le PIRE statut des
    contrôles (VALIDE < ACCEPTABLE_AVEC_RESERVE < A_REPRENDRE < INVALIDE).

    Contrôles conditionnels (non exécutés → absents de `controles`) :
    - corruption : exécuté si image=None (INVALIDE d'office) ou si
      `meta.sha256_annonce` ET `meta.donnees` sont fournis ;
    - iso : exécuté si `meta.iso` est fourni ;
    - flou / expositions : exécutés si l'image est présente ;
    - optique masquée : exécuté si image et `meta.reference` présentes.
    """
    mesures: dict[str, Any] = {}
    statuts: list[StatutVue] = []

    # Fichier corrompu (image absente ou sha divergent) → INVALIDE.
    if image is None:
        mesures["fichier_corrompu"] = controles.IMAGE_ABSENTE
        statuts.append(StatutVue.INVALIDE)
    elif meta.sha256_annonce is not None and meta.donnees is not None:
        statut, mesure = controles.controle_corruption(
            meta.donnees, meta.sha256_annonce
        )
        mesures["fichier_corrompu"] = mesure
        statuts.append(statut)

    # ISO hors plage (métadonnée, exécutable même sans image).
    if meta.iso is not None:
        statut, mesure = controles.controle_iso(meta.iso, config)
        mesures["iso"] = mesure
        statuts.append(statut)

    if image is not None:
        statut, mesure = controles.controle_flou(image, config)
        mesures["flou"] = mesure
        statuts.append(statut)

        statut, mesure = controles.controle_surexposition(image, config)
        mesures["surexposition"] = mesure
        statuts.append(statut)

        statut, mesure = controles.controle_sousexposition(image, config)
        mesures["sousexposition"] = mesure
        statuts.append(statut)

        if meta.reference is not None:
            statut, mesure = controles.controle_optique(
                image, meta.reference, config
            )
            mesures["optique_masquee"] = mesure
            statuts.append(statut)

    return ResultatQc(
        nom_vue=meta.nom_vue, statut=pire_statut(statuts), controles=mesures
    )


def controler_sequence(
    attendues: Sequence[str], recues: Sequence[str]
) -> ResultatSequence:
    """Contrôle de séquence : vues manquantes, doublons, perte d'index.

    Aucune tolérance : toute vue attendue absente est listée dans
    `manquantes`, toute vue reçue plus d'une fois dans `doublons`, toute
    vue reçue hors liste attendue dans `inattendues`.
    """
    comptes = Counter(recues)
    manquantes = tuple(v for v in attendues if comptes[v] == 0)
    doublons = tuple(v for v, n in comptes.items() if n > 1)
    ensemble_attendues = set(attendues)
    inattendues = tuple(v for v in comptes if v not in ensemble_attendues)
    conforme = not manquantes and not doublons and not inattendues
    return ResultatSequence(
        manquantes=manquantes,
        doublons=doublons,
        inattendues=inattendues,
        conforme=conforme,
    )


def statut_dossier(
    resultats: Sequence[ResultatQc], vues_obligatoires: Sequence[str]
) -> StatutDossier:
    """Statut du dossier à partir des résultats de vues (EXG-QLT-011).

    Une vue OBLIGATOIRE INVALIDE ou manquante → dossier non complet,
    non certifiable. Une vue obligatoire A_REPRENDRE → complet mais non
    certifiable (à reprendre avant certification, cf. QUESTIONS.md).
    Si une vue apparaît plusieurs fois, son PIRE statut est retenu.
    """
    pire_par_vue: dict[str, StatutVue] = {}
    for r in resultats:
        courant = pire_par_vue.get(r.nom_vue)
        if courant is None or SEVERITE[r.statut] > SEVERITE[courant]:
            pire_par_vue[r.nom_vue] = r.statut

    manquantes = tuple(v for v in vues_obligatoires if v not in pire_par_vue)
    invalides = tuple(
        v
        for v in vues_obligatoires
        if pire_par_vue.get(v) is StatutVue.INVALIDE
    )
    a_reprendre = tuple(
        v
        for v in vues_obligatoires
        if pire_par_vue.get(v) is StatutVue.A_REPRENDRE
    )

    complet = not manquantes and not invalides
    certifiable = complet and not a_reprendre
    return StatutDossier(
        complet=complet,
        certifiable=certifiable,
        vues_manquantes=manquantes,
        vues_invalides=invalides,
        vues_a_reprendre=a_reprendre,
    )

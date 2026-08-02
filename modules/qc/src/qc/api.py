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
    - corruption : image=None → INVALIDE ("IMAGE_ABSENTE") ; image de forme
      dégénérée (vide ou < 3×3) → INVALIDE ("IMAGE_DEGENEREE") ; sha vérifié
      si `meta.sha256_annonce` ET `meta.donnees` sont fournis, sinon la trace
      "sha_non_verifiable" est enregistrée (non bloquante) ;
    - iso : exécuté si `meta.iso` est fourni ;
    - flou / expositions : exécutés si l'image est présente et exploitable ;
    - optique masquée : exécuté si image et `meta.reference` présentes.

    Contrat d'erreur (violation du contrat d'appel amont, pas une mauvaise
    image — cf. QUESTIONS.md) :
    - image non-2D (1D, 3D, …) → ValueError ;
    - `meta.reference` de forme différente de l'image → ValueError.

    Aucune mesure NaN ne peut produire un statut : toute mesure NaN force
    le statut INVALIDE (garde défensive).
    """
    mesures: dict[str, Any] = {}
    statuts: list[StatutVue] = []

    image_exploitable = False
    if image is None:
        # Fichier corrompu : image absente → INVALIDE.
        mesures["fichier_corrompu"] = controles.IMAGE_ABSENTE
        statuts.append(StatutVue.INVALIDE)
    else:
        img = np.asarray(image)
        if img.ndim != 2:
            raise ValueError(
                f"controler_vue: image 2D attendue, reçu ndim={img.ndim} "
                f"(shape={img.shape}) — violation du contrat d'appel"
            )
        if meta.reference is not None:
            ref = np.asarray(meta.reference)
            if ref.shape != img.shape:
                raise ValueError(
                    "controler_vue: meta.reference de forme "
                    f"{ref.shape} != image {img.shape} — violation du "
                    "contrat d'appel (broadcasting interdit)"
                )
        if img.size == 0 or img.shape[0] < 3 or img.shape[1] < 3:
            # Image dégénérée : aucun contrôle image n'est calculable
            # (le laplacien exigerait >= 3×3) → INVALIDE d'office.
            mesures["fichier_corrompu"] = controles.IMAGE_DEGENEREE
            statuts.append(StatutVue.INVALIDE)
        elif meta.sha256_annonce is not None and meta.donnees is not None:
            image_exploitable = True
            statut, mesure = controles.controle_corruption(
                meta.donnees, meta.sha256_annonce
            )
            mesures["fichier_corrompu"] = mesure
            statuts.append(statut)
        else:
            # Sha non vérifiable (annonce ou bytes manquants) : trace
            # non bloquante (durcissement Q8, cf. QUESTIONS.md).
            image_exploitable = True
            mesures["fichier_corrompu"] = controles.SHA_NON_VERIFIABLE

    # ISO hors plage (métadonnée, exécutable même sans image).
    if meta.iso is not None:
        statut, mesure = controles.controle_iso(meta.iso, config)
        mesures["iso"] = mesure
        statuts.append(statut)

    if image is not None and image_exploitable:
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

    statut_final = pire_statut(statuts)
    if _contient_nan(mesures):
        # Garde défensive : aucune mesure NaN ne peut produire un statut
        # exploitable — un NaN force INVALIDE.
        statut_final = StatutVue.INVALIDE
    return ResultatQc(nom_vue=meta.nom_vue, statut=statut_final, controles=mesures)


def _contient_nan(mesures: dict[str, Any]) -> bool:
    """True si une valeur mesurée (y compris imbriquée) est NaN."""
    a_verifier: list[Any] = list(mesures.values())
    while a_verifier:
        valeur = a_verifier.pop()
        if isinstance(valeur, dict):
            a_verifier.extend(valeur.values())
        elif isinstance(valeur, float) and valeur != valeur:  # NaN
            return True
    return False


def controler_sequence(
    attendues: Sequence[str], recues: Sequence[str]
) -> ResultatSequence:
    """Contrôle de séquence : vues manquantes, doublons, perte d'index.

    Aucune tolérance, et la MULTIPLICITÉ est vérifiée : une vue attendue
    deux fois et reçue une fois est manquante (une occurrence par déficit
    dans `manquantes`) ; une vue reçue plus de fois qu'attendue est un
    doublon ; toute vue reçue hors liste attendue est dans `inattendues`
    (perte d'index).
    """
    comptes_attendues = Counter(attendues)
    comptes_recues = Counter(recues)
    manquantes: list[str] = []
    deja_comptees: Counter[str] = Counter()
    for v in attendues:
        deja_comptees[v] += 1
        if deja_comptees[v] > comptes_recues[v]:
            manquantes.append(v)
    doublons = tuple(
        v
        for v, n in comptes_recues.items()
        if n > max(comptes_attendues[v], 1)
    )
    inattendues = tuple(v for v in comptes_recues if comptes_attendues[v] == 0)
    manquantes = tuple(manquantes)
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

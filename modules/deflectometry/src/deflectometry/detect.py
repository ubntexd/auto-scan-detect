"""Détection de bosses sur la carte de courbure (EXG-ECL-023/025).

`detect_bumps` ne lit QUE la courbure et la carte de qualité : jamais
l'image brute, jamais les phases. La détection est purement déterministe
(traitement du signal, pas d'apprentissage).
"""

from __future__ import annotations

import math

import numpy as np

from ._ops import (
    composantes_connexes,
    dilate,
    moyenne_boite_masquee,
    remplissage_depuis,
)
from .config import DeflectoConfig
from .types import BumpZone, QualitePixel

# Facteur d'échelle de l'écart absolu médian vers l'écart-type d'une loi
# normale (constante statistique standard).
_MAD_VERS_SIGMA = 1.4826

# Identité gaussienne utilisée pour l'estimation de profondeur : pour une
# bosse z = h·exp(-r²/(2·sigma²)), l'intégrale du laplacien sur le lobe
# central (r < sigma·sqrt(2), zone où le laplacien garde le signe du pic)
# vaut -4·pi·h/e. D'où h = |somme(courbure)·aire_px| · e/(4·pi).
_FACTEUR_PROFONDEUR = math.e / (4.0 * math.pi)


def detect_bumps(
    courbure: np.ndarray, qualite: np.ndarray, config: DeflectoConfig
) -> list[BumpZone]:
    """Détecte les bosses/creux sur la carte de courbure.

    Args:
        courbure: laplacien de la surface (mm^-1), forme (H, W).
        qualite: masque uint8 (:class:`QualitePixel`), même forme.
        config: seuils et géométrie (:class:`DeflectoConfig`).

    Returns:
        Liste de :class:`BumpZone`, triée par score décroissant. Seuls les
        pixels EXPLOITABLE (marge de sécurité déduite) participent
        (EXG-ECL-026).
    """
    courbure = np.asarray(courbure, dtype=np.float32)
    if courbure.shape != qualite.shape:
        raise ValueError("courbure et qualite doivent avoir la même forme")

    invalide = qualite != np.uint8(QualitePixel.EXPLOITABLE)
    if config.marge_qualite_px > 0:
        invalide = dilate(invalide, config.marge_qualite_px)
    valide = ~invalide
    if not valide.any():
        return []

    # Lissage restreint aux pixels valides.
    lisse = moyenne_boite_masquee(courbure, valide, config.lissage_px)
    lisse[~valide] = 0.0

    # Seuil adaptatif : plancher physique (bosse seuil, dérivé de la config)
    # ou k·sigma robuste du bruit de courbure (écart absolu médian).
    vals = lisse[valide]
    mediane = float(np.median(vals))
    sigma = _MAD_VERS_SIGMA * float(np.median(np.abs(vals - mediane)))
    seuil = max(config.plancher_courbure_mm_inv, config.k_sigma_detection * sigma)
    del vals

    candidats = valide & (np.abs(lisse) >= seuil)
    if not candidats.any():
        return []

    aire_px_mm2 = config.gsd_mm_px * config.gsd_mm_px
    zones: list[BumpZone] = []
    for comp in composantes_connexes(candidats):
        if comp.shape[0] < config.aire_min_px:
            continue
        cy, cx = comp[:, 0], comp[:, 1]
        vals_comp = lisse[cy, cx]
        i_pic = int(np.argmax(np.abs(vals_comp)))
        pic = float(vals_comp[i_pic])
        signe = 1.0 if pic >= 0 else -1.0

        # Lobe central : pixels valides de même signe que le pic et
        # d'amplitude >= frac_lobe·|pic|, connexes à la composante.
        masque_lobe = valide & (signe * lisse >= config.frac_lobe * abs(pic))
        lobe = remplissage_depuis(masque_lobe, comp)
        ly, lx = lobe[:, 0], lobe[:, 1]
        vals_lobe = lisse[ly, lx]

        profondeur = (
            abs(float(vals_lobe.sum(dtype=np.float64)))
            * aire_px_mm2
            * _FACTEUR_PROFONDEUR
        )
        # Pour une gaussienne, |laplacien au pic| = 2·h/sigma².
        sigma_mm = math.sqrt(2.0 * profondeur / abs(pic)) if pic else 0.0
        diametre = 6.0 * sigma_mm

        poids = np.abs(vals_lobe)
        somme_poids = float(poids.sum())
        centre = (
            float((lx * poids).sum() / somme_poids),
            float((ly * poids).sum() / somme_poids),
        )
        bbox = (int(cx.min()), int(cy.min()), int(cx.max()), int(cy.max()))

        # Score dans [0, 1] (EXG-GEN-010) : 0,5 pour une bosse exactement à
        # la profondeur seuil, saturé à 1 au double du seuil.
        score = float(
            np.clip(profondeur / (2.0 * config.profondeur_min_mm), 0.0, 1.0)
        )
        zones.append(
            BumpZone(
                bbox_px=bbox,
                centre_px=centre,
                profondeur_estimee_mm=profondeur,
                diametre_estime_mm=diametre,
                # Une bosse (protubérance, z > 0 vers la caméra) a un
                # laplacien NÉGATIF au pic ; un creux, positif.
                est_creux=bool(pic > 0.0),
                score=score,
                confirmee_par_deflectometrie=score >= config.seuil_confirmation,
            )
        )

    zones.sort(key=lambda z: z.score, reverse=True)
    return zones

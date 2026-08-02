"""Contrôles unitaires du tableau §24.1 (v1 logicielle).

Chaque contrôle est une fonction pure : (données, config) -> (statut, mesure).
Aucun seuil en dur : tout vient de QcConfig. Aucune E/S fichier : le sha256
est recalculé sur des bytes passés en paramètre.
"""

from __future__ import annotations

import hashlib
from typing import Any

import numpy as np

from .config import QcConfig
from .statuts import StatutVue

#: Mesure émise par le contrôle « fichier corrompu » quand image=None.
IMAGE_ABSENTE = "IMAGE_ABSENTE"
#: Mesure émise quand l'image est de forme dégénérée (vide ou < 3×3).
IMAGE_DEGENEREE = "IMAGE_DEGENEREE"
#: Trace émise quand le sha ne peut pas être vérifié (annonce ou bytes absents).
SHA_NON_VERIFIABLE = "sha_non_verifiable"


def _normaliser(image: np.ndarray) -> np.ndarray:
    """Image en float64 dans [0, 1] (dynamique du dtype pour les entiers)."""
    img = np.asarray(image)
    if np.issubdtype(img.dtype, np.integer):
        return img.astype(np.float64) / float(np.iinfo(img.dtype).max)
    return img.astype(np.float64)


def variance_laplacien(image: np.ndarray) -> float:
    """Variance du laplacien (noyau 4-connexe) de l'image normalisée [0, 1]."""
    f = _normaliser(image)
    lap = (
        -4.0 * f[1:-1, 1:-1]
        + f[:-2, 1:-1]
        + f[2:, 1:-1]
        + f[1:-1, :-2]
        + f[1:-1, 2:]
    )
    return float(lap.var())


def controle_flou(image: np.ndarray, config: QcConfig) -> tuple[StatutVue, float]:
    """Flou de mise au point : < seuil → INVALIDE ; zone grise → RÉSERVE."""
    mesure = variance_laplacien(image)
    if mesure < config.seuil_flou_invalide:
        return StatutVue.INVALIDE, mesure
    if mesure < config.seuil_flou_reserve:
        return StatutVue.ACCEPTABLE_AVEC_RESERVE, mesure
    return StatutVue.VALIDE, mesure


def controle_surexposition(image: np.ndarray, config: QcConfig) -> tuple[StatutVue, float]:
    """% pixels >= seuil_saturation ; > pct_surexposition_max → INVALIDE."""
    img = np.asarray(image)
    pct = float(100.0 * np.count_nonzero(img >= config.seuil_saturation) / img.size)
    statut = StatutVue.INVALIDE if pct > config.pct_surexposition_max else StatutVue.VALIDE
    return statut, pct


def controle_sousexposition(image: np.ndarray, config: QcConfig) -> tuple[StatutVue, float]:
    """% pixels <= seuil_noir ; > pct_sousexposition_max → INVALIDE."""
    img = np.asarray(image)
    pct = float(100.0 * np.count_nonzero(img <= config.seuil_noir) / img.size)
    statut = StatutVue.INVALIDE if pct > config.pct_sousexposition_max else StatutVue.VALIDE
    return statut, pct


def controle_iso(iso: int, config: QcConfig) -> tuple[StatutVue, int]:
    """ISO hors plage : > iso_max → ACCEPTABLE_AVEC_RESERVE (EXG-PHY-021)."""
    statut = (
        StatutVue.ACCEPTABLE_AVEC_RESERVE if iso > config.iso_max else StatutVue.VALIDE
    )
    return statut, iso


def controle_corruption(
    donnees: bytes, sha256_annonce: str
) -> tuple[StatutVue, dict[str, Any]]:
    """Fichier corrompu : sha256 recalculé sur les bytes vs sha annoncé."""
    sha = hashlib.sha256(donnees).hexdigest()
    conforme = sha == sha256_annonce
    statut = StatutVue.VALIDE if conforme else StatutVue.INVALIDE
    return statut, {"sha256_recalcule": sha, "conforme": conforme}


def controle_optique(
    image: np.ndarray, reference: np.ndarray, config: QcConfig
) -> tuple[StatutVue, float]:
    """Optique masquée/souillée : écart moyen vs référence, en % de la dynamique.

    dérive > derive_reference_max_pct → A_REPRENDRE.
    """
    img = _normaliser(image)
    ref = _normaliser(reference)
    derive = float(100.0 * np.mean(np.abs(img - ref)))
    statut = (
        StatutVue.A_REPRENDRE
        if derive > config.derive_reference_max_pct
        else StatutVue.VALIDE
    )
    return statut, derive

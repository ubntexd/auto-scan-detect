"""Reconstruction déflectométrique : 8 images de phase -> phase, pente,
courbure, qualité (§16.5, EXG-ECL-021/022/023/026).

Modèle optique (identique à celui du générateur de tests, documenté ici
comme contrat de calcul) :

- le panneau affiche un motif sinusoïdal de période ``periode_motif_mm``
  (exprimée sur la surface) ; caméra quasi-télécentrique face à la surface ;
- pour une surface plane, la phase observée est une rampe linéaire
  (porteuse) ; une pente locale s de la surface décale le point du panneau
  vu par réflexion spéculaire de ``2·d·s`` (d = distance surface-panneau),
  d'où ``phi = (2·pi/T)·(u_plan + 2·d·s)`` ;
- la phase étant proportionnelle à la PENTE locale (plus la porteuse), la
  courbure (laplacien de z) s'obtient par différences centrées PREMIÈRES de
  la phase repliée, porteuse soustraite : aucun dépliement n'est nécessaire
  tant que ``|dphi| < pi`` par pixel (ce qui borne la pente mesurable, cf.
  QUESTIONS.md).
"""

from __future__ import annotations

import numpy as np

from ._ops import ajuste_plan, unwrap_2d, wrap_pi
from .config import DeflectoConfig
from .types import (
    INDEX_IMAGES_H,
    INDEX_IMAGES_V,
    NB_IMAGES,
    DeflectoResult,
    QualitePixel,
)


def _phase_4_buckets(quatre: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Algorithme 4-buckets (EXG-ECL-021).

    I_k = A + B·cos(phi + k·pi/2), k = 0..3 (index_phase du contrat), d'où
    I3 - I1 = 2·B·sin(phi) et I0 - I2 = 2·B·cos(phi).

    Renvoie (phase repliée, amplitude de modulation B, intensité moyenne A).
    """
    sin2b = quatre[3] - quatre[1]
    cos2b = quatre[0] - quatre[2]
    phase = np.arctan2(sin2b, cos2b)
    modulation = 0.5 * np.hypot(sin2b, cos2b)
    moyenne = quatre.mean(axis=0)
    return phase, modulation, moyenne


def _courbure_axe(
    phase: np.ndarray, axis: int, porteuse_rad_px: float, echelle: float
) -> np.ndarray:
    """d²z/du² le long d'un axe par différence centrée de la phase repliée.

    phi = porteuse + (4·pi·d/T)·pente, donc la dérivée de phi par pixel,
    porteuse retirée, est proportionnelle à la courbure. Les différences
    voisines sont repliées dans ]-pi, pi] puis moyennées (différence
    centrée). Le bord (1 px de chaque côté le long de `axis`) est laissé à 0.
    """
    d = wrap_pi(np.diff(phase.astype(np.float32, copy=False), axis=axis))
    porteuse = np.float32(porteuse_rad_px)
    fac = np.float32(echelle)
    out = np.zeros(phase.shape, dtype=np.float32)
    if axis == 1:
        out[:, 1:-1] = (
            np.float32(0.5) * (d[:, 1:] + d[:, :-1]) - porteuse
        ) * fac
    else:
        out[1:-1, :] = (
            np.float32(0.5) * (d[1:, :] + d[:-1, :]) - porteuse
        ) * fac
    return out


def reconstruct(images: np.ndarray, config: DeflectoConfig) -> DeflectoResult:
    """Chaîne complète phase -> pente -> courbure -> qualité.

    Args:
        images: tableau (8, H, W), intensités normalisées [0, 1].
            Ordre contractuel §21.1 : STRUCTUREE_H phases 0..3
            (décalées de pi/2) puis STRUCTUREE_V phases 0..3.
        config: géométrie et seuils (:class:`DeflectoConfig`).

    Returns:
        :class:`DeflectoResult` (cartes float32, qualité uint8).
    """
    images = np.asarray(images)
    if images.ndim != 3 or images.shape[0] != NB_IMAGES:
        raise ValueError(
            f"images doit être de forme (8, H, W), reçu {images.shape}"
        )
    im = images.astype(np.float32, copy=False)

    phase_h, mod_h, moy_h = _phase_4_buckets(im[INDEX_IMAGES_H])
    phase_v, mod_v, moy_v = _phase_4_buckets(im[INDEX_IMAGES_V])

    # Qualité par amplitude de modulation + saturation (EXG-ECL-026).
    exploitable = (
        (mod_h >= config.seuil_modulation)
        & (mod_v >= config.seuil_modulation)
        & (moy_h <= config.seuil_saturation)
        & (moy_v <= config.seuil_saturation)
    )
    qualite = np.where(
        exploitable,
        np.uint8(QualitePixel.EXPLOITABLE),
        np.uint8(QualitePixel.NON_EXPLOITABLE),
    )
    modulation = np.minimum(mod_h, mod_v)

    t = config.periode_motif_mm
    d = config.distance_surface_panneau_mm
    gsd = config.gsd_mm_px

    # phi = (2·pi/T)·(u_plan + 2·d·s)  =>  s = (phi - phi_plan)·T/(4·pi·d)
    # et  d²z/dx² = ds/dx = (dphi/dpx - porteuse) · T/(4·pi·d·gsd).
    echelle_pente = t / (4.0 * np.pi * d)
    echelle_courbure = echelle_pente / gsd
    # Porteuse par pixel de la rampe plane : (2·pi/T)·gsd (modèle §16.5 ;
    # sur banc réel, cette valeur viendra de l'étalonnage plan de référence).
    porteuse_rad_px = 2.0 * np.pi * gsd / t

    # Courbure : les deux orientations sont combinées (EXG-ECL-022) en
    # laplacien de la surface, d²z/dx² (depuis H) + d²z/dy² (depuis V).
    courbure = _courbure_axe(
        phase_h, axis=1, porteuse_rad_px=porteuse_rad_px, echelle=echelle_courbure
    )
    courbure += _courbure_axe(
        phase_v, axis=0, porteuse_rad_px=porteuse_rad_px, echelle=echelle_courbure
    )

    # Pentes : dépliement + retrait de la porteuse (plan ajusté sur les
    # pixels exploitables).
    u_h = unwrap_2d(phase_h, axis=1)
    u_h -= ajuste_plan(u_h, exploitable)
    pente_x = (u_h * echelle_pente).astype(np.float32)
    del u_h
    u_v = unwrap_2d(phase_v, axis=0)
    u_v -= ajuste_plan(u_v, exploitable)
    pente_y = (u_v * echelle_pente).astype(np.float32)
    del u_v

    return DeflectoResult(
        phase_h=phase_h.astype(np.float32, copy=False),
        phase_v=phase_v.astype(np.float32, copy=False),
        pente_x=pente_x,
        pente_y=pente_y,
        courbure=courbure.astype(np.float32, copy=False),
        qualite=qualite,
        modulation=modulation.astype(np.float32, copy=False),
    )

"""API du module registration — recalage avant/après (§28).

Fonctions pures numpy. Aucune E/S, aucun seuil en dur (tout vient de
``RecalageConfig``). Les cas dégénérés (points insuffisants, colinéaires,
résidu explosif, entrées invalides) produisent un résultat
``NON_COMPARABLE`` avec motif explicite — JAMAIS d'exception (EXG-IA-033).

Le recalage ne revendique JAMAIS un alignement pixel-parfait : le résidu
RMS est exposé dans tous les cas (EXG-IA-031), ``inf`` quand aucune
estimation n'est possible.
"""

from __future__ import annotations

import math

import numpy as np

from .config import RecalageConfig
from .types import (
    AppariementZones,
    PaireZones,
    Pose,
    ResultatRecalage,
    TransformationSimilitude,
    Zone,
)

#: Rapport minimal entre les deux valeurs singulières du nuage centré :
#: en dessous, les points sont colinéaires (ou confondus) → dégénéré.
_RATIO_COLINEARITE = 1e-9

__all__ = ["recaler", "comparer_zones", "verifier_repetabilite"]


# ---------------------------------------------------------------------------
# Recalage (EXG-IA-030..033, EXG-PHY-049)
# ---------------------------------------------------------------------------


def _resultat_degenere(motif: str, n_points: int = 0) -> ResultatRecalage:
    """Résultat NON_COMPARABLE d'un cas dégénéré — résidu exposé (inf)."""
    return ResultatRecalage(
        transformation=None,
        score=0.0,
        residu_rms_px=math.inf,
        comparable=False,
        motif=motif,
        n_points_utilises=n_points,
    )


def _points_degeneres(points: np.ndarray) -> bool:
    """Vrai si le nuage centré est colinéaire ou confondu."""
    centres = points - points.mean(axis=0)
    valeurs = np.linalg.svd(centres, compute_uv=False)
    return bool(valeurs[1] <= _RATIO_COLINEARITE * max(valeurs[0], 1.0))


def _estimer_similitude(
    p: np.ndarray, q: np.ndarray
) -> TransformationSimilitude:
    """Similitude 2D aux moindres carrés (forme fermée, type Umeyama)."""
    mu_p = p.mean(axis=0)
    mu_q = q.mean(axis=0)
    pc = p - mu_p
    qc = q - mu_q
    var_p = float((pc**2).sum()) / len(p)
    sigma = qc.T @ pc / len(p)
    u, d, vt = np.linalg.svd(sigma)
    correction = np.eye(2)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        correction[1, 1] = -1.0
    rot = u @ correction @ vt
    echelle = float((d * np.diag(correction)).sum()) / var_p
    t = mu_q - echelle * (rot @ mu_p)
    return TransformationSimilitude(
        echelle=echelle,
        rotation_rad=float(math.atan2(rot[1, 0], rot[0, 0])),
        tx=float(t[0]),
        ty=float(t[1]),
    )


def _residus(
    transformation: TransformationSimilitude, p: np.ndarray, q: np.ndarray
) -> np.ndarray:
    return np.linalg.norm(transformation.appliquer(p) - q, axis=1)


def recaler(
    points_avant: np.ndarray,
    points_apres: np.ndarray,
    config: RecalageConfig,
) -> ResultatRecalage:
    """Estime la similitude 2D avant → après sur points appariés.

    Moindres carrés avec écrêtage des aberrants : à chaque passe, la
    fraction ``config.fraction_aberrants`` des points au résidu le plus
    élevé est écartée et la similitude ré-estimée (EXG-IA-030).
    """
    p = np.asarray(points_avant, dtype=float)
    q = np.asarray(points_apres, dtype=float)

    if p.ndim != 2 or q.ndim != 2 or p.shape[1] != 2 or q.shape[1] != 2:
        return _resultat_degenere("entrees_invalides: attendu [N, 2]")
    if p.shape[0] != q.shape[0]:
        return _resultat_degenere(
            f"entrees_invalides: {p.shape[0]} points avant vs "
            f"{q.shape[0]} apres"
        )
    n = p.shape[0]
    if n < config.n_points_min:
        return _resultat_degenere(
            f"points_insuffisants: {n} < {config.n_points_min}", n
        )
    if not (np.isfinite(p).all() and np.isfinite(q).all()):
        return _resultat_degenere("entrees_invalides: valeurs non finies", n)
    if _points_degeneres(p) or _points_degeneres(q):
        return _resultat_degenere("points_colineaires", n)

    # Écrêtage des aberrants : moindres carrés ré-itérés sur les
    # n_garder meilleurs résidus (jamais moins que n_points_min).
    n_garder = max(config.n_points_min, n - int(config.fraction_aberrants * n))
    actifs = np.arange(n)
    transformation = _estimer_similitude(p, q)
    for _ in range(max(0, config.iterations_ecretage)):
        ordre = np.argsort(_residus(transformation, p, q), kind="stable")
        actifs = np.sort(ordre[:n_garder])
        if _points_degeneres(p[actifs]) or _points_degeneres(q[actifs]):
            return _resultat_degenere("points_colineaires", int(len(actifs)))
        transformation = _estimer_similitude(p[actifs], q[actifs])

    residu_rms = float(
        np.sqrt(np.mean(_residus(transformation, p[actifs], q[actifs]) ** 2))
    )
    if not math.isfinite(residu_rms):
        return _resultat_degenere("residu_non_fini", int(len(actifs)))

    # Score EXG-IA-032 : strictement décroissant avec le résidu RMS
    # normalisé par config.residu_reference_px ; 1 à résidu nul.
    score = 1.0 / (1.0 + residu_rms / config.residu_reference_px)

    if residu_rms > config.residu_max_px:
        comparable, motif = False, (
            f"residu_explosif: {residu_rms:.2f} px > "
            f"{config.residu_max_px:.2f} px"
        )
    elif score < config.seuil_score:
        comparable, motif = False, (
            f"score_insuffisant: {score:.3f} < {config.seuil_score:.3f}"
        )
    else:
        comparable, motif = True, None

    return ResultatRecalage(
        transformation=transformation,
        score=score,
        residu_rms_px=residu_rms,
        comparable=comparable,
        motif=motif,
        n_points_utilises=int(len(actifs)),
    )


# ---------------------------------------------------------------------------
# Comparaison de zones (EXG-IA-034)
# ---------------------------------------------------------------------------


def comparer_zones(
    zones_avant: list[Zone] | tuple[Zone, ...],
    zones_apres: list[Zone] | tuple[Zone, ...],
    transformation: TransformationSimilitude | None,
    config: RecalageConfig,
) -> AppariementZones:
    """Apparie les zones fonctionnelles avant/après — jamais au pixel.

    Les centres des zones avant sont transformés dans le repère après ;
    une paire est retenue si la distance entre centres est strictement
    inférieure à ``config.seuil_appariement_mm`` (appariement glouton
    par distance croissante, chaque zone utilisée au plus une fois).
    Les zones sans vis-à-vis sont orphelines. ``transformation`` absente
    (face NON_COMPARABLE) → toutes les zones sont orphelines, sans
    exception. La ``config`` versionnée est OBLIGATOIRE : aucun seuil
    par défaut silencieux (arbitrage gardien, QUESTIONS.md pts 3/4).
    """
    ids_avant = tuple(z.identifiant for z in zones_avant)
    ids_apres = tuple(z.identifiant for z in zones_apres)

    if transformation is None or not zones_avant or not zones_apres:
        return AppariementZones(
            paires=(),
            orphelines_avant=ids_avant,
            orphelines_apres=ids_apres,
        )

    centres_avant = transformation.appliquer(
        np.array([[z.centre_x_px, z.centre_y_px] for z in zones_avant])
    )
    centres_apres = np.array(
        [[z.centre_x_px, z.centre_y_px] for z in zones_apres]
    )
    distances_mm = (
        np.linalg.norm(
            centres_avant[:, None, :] - centres_apres[None, :, :], axis=2
        )
        * config.mm_par_px
    )

    candidates = [
        (float(distances_mm[i, j]), i, j)
        for i in range(len(zones_avant))
        for j in range(len(zones_apres))
        if distances_mm[i, j] < config.seuil_appariement_mm
    ]
    candidates.sort()

    paires: list[PaireZones] = []
    avant_utilises: set[int] = set()
    apres_utilises: set[int] = set()
    for distance, i, j in candidates:
        if i in avant_utilises or j in apres_utilises:
            continue
        avant_utilises.add(i)
        apres_utilises.add(j)
        paires.append(PaireZones(ids_avant[i], ids_apres[j], distance))

    return AppariementZones(
        paires=tuple(paires),
        orphelines_avant=tuple(
            ids_avant[i] for i in range(len(ids_avant)) if i not in avant_utilises
        ),
        orphelines_apres=tuple(
            ids_apres[j] for j in range(len(ids_apres)) if j not in apres_utilises
        ),
    )


# ---------------------------------------------------------------------------
# Répétabilité de pose (EXG-PHY-048)
# ---------------------------------------------------------------------------


def verifier_repetabilite(
    pose_avant: Pose, pose_apres: Pose, config: RecalageConfig
) -> bool:
    """Vrai si |Δx|, |Δy| ≤ 50 mm et |Δlacet| ≤ 1,5° (défauts CDC).

    Les bornes sont INCLUSES : 50 mm exactement est conforme.
    L'écart de lacet est ramené dans ]−180°, 180°].
    """
    dx = abs(pose_apres.x_mm - pose_avant.x_mm)
    dy = abs(pose_apres.y_mm - pose_avant.y_mm)
    dlacet = abs(
        (pose_apres.lacet_deg - pose_avant.lacet_deg + 180.0) % 360.0 - 180.0
    )
    return (
        dx <= config.ecart_position_max_mm
        and dy <= config.ecart_position_max_mm
        and dlacet <= config.ecart_lacet_max_deg
    )

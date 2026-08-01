"""Détection de bosses sur la carte de courbure uniquement (EXG-ECL-023)."""

from __future__ import annotations

import numpy as np

from deflectometry.config import DeflectoConfig
from deflectometry.types import BumpZone, QualitePixel


def _local_maxima_mask(mag: np.ndarray, seuil: float) -> np.ndarray:
    """Pics locaux 3×3 au-dessus du seuil (numpy pur)."""
    above = mag > seuil
    peaks = above.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            shifted = np.roll(np.roll(mag, dy, axis=0), dx, axis=1)
            peaks &= mag >= shifted
    peaks[0, :] = False
    peaks[-1, :] = False
    peaks[:, 0] = False
    peaks[:, -1] = False
    return peaks


def _nms(ys: np.ndarray, xs: np.ndarray, vals: np.ndarray, min_dist: int) -> list[int]:
    """Non-maximum suppression sur liste de pics, retourne indices gardés."""
    order = np.argsort(-vals)
    kept: list[int] = []
    for idx in order:
        y, x = int(ys[idx]), int(xs[idx])
        if any(
            (y - int(ys[k])) ** 2 + (x - int(xs[k])) ** 2 < min_dist**2 for k in kept
        ):
            continue
        kept.append(int(idx))
    return kept


def _score_zone(
    diametre_mm: float,
    profondeur_mm: float,
    qualite_frac: float,
    config: DeflectoConfig,
) -> float:
    """Score ∈ [0, 1] (EXG-GEN-010) relatif aux seuils table §10."""
    r_d = diametre_mm / config.diametre_ref_mm
    r_p = profondeur_mm / config.profondeur_ref_mm
    term_d = min(r_d, 1.5) / 1.5
    term_p = min(r_p, 1.5) / 1.5
    raw = 0.4 * term_d + 0.4 * term_p + 0.2 * float(np.clip(qualite_frac, 0.0, 1.0))
    return float(np.clip(raw, 0.0, 1.0))


def detect_bumps(
    courbure: np.ndarray,
    qualite: np.ndarray,
    config: DeflectoConfig,
) -> list[BumpZone]:
    """Détecte les bosses sur ``courbure`` restreinte aux pixels EXPLOITABLE.

    Une bosse (z > 0 gaussien) produit un minimum de courbure (∇²z < 0) en son
    centre. On cherche donc les pics de ``-courbure``, pas de ``|courbure|``,
    pour ignorer l'anneau de courbure positive périphérique.

    Ne lit QUE la courbure et la qualité (EXG-ECL-023) — pas d'image brute.
    """
    if courbure.shape != qualite.shape:
        raise ValueError("courbure et qualite doivent avoir la même forme")

    exploitable = qualite == int(QualitePixel.EXPLOITABLE)
    # Intensité de bosse : −κ (positive au sommet d'une bosse)
    response = np.where(exploitable, -courbure, 0.0).astype(np.float32, copy=False)

    seuil = config.seuil_courbure_abs
    peaks = _local_maxima_mask(response, seuil)
    ys, xs = np.nonzero(peaks)
    if ys.size == 0:
        return []

    vals = response[ys, xs]
    # NMS à l'échelle de la bosse de référence
    min_dist = max(
        config.nms_min_distance_px,
        int(np.ceil(2.0 * config.sigma_ref_mm / config.gsd_mm_px)),
    )
    kept = _nms(ys, xs, vals, min_dist)

    sigma_ref_px = config.sigma_ref_mm / config.gsd_mm_px
    half = max(2, int(np.ceil(config.fenetre_mesure_sigma * sigma_ref_px)))
    h, w = courbure.shape

    zones: list[BumpZone] = []
    for idx in kept:
        cy, cx = int(ys[idx]), int(xs[idx])
        y0, y1 = max(0, cy - half), min(h, cy + half + 1)
        x0, x1 = max(0, cx - half), min(w, cx + half + 1)

        patch_resp = response[y0:y1, x0:x1]
        patch_q = exploitable[y0:y1, x0:x1]
        patch_c = courbure[y0:y1, x0:x1]

        # Noyau κ < 0 (jusqu'au zéro de ∇²z ≈ σ√2 pour un gaussien)
        region = (patch_c < 0.0) & patch_q & (patch_resp > 0.0)
        py, px = cy - y0, cx - x0
        if patch_c[py, px] >= 0.0:
            continue

        mask = np.zeros_like(region, dtype=bool)
        stack = [(py, px)]
        mask[py, px] = True
        while stack:
            yy, xx = stack.pop()
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = yy + dy, xx + dx
                if (
                    0 <= ny < region.shape[0]
                    and 0 <= nx < region.shape[1]
                    and region[ny, nx]
                    and not mask[ny, nx]
                ):
                    mask[ny, nx] = True
                    stack.append((ny, nx))

        area_px = int(mask.sum())
        if area_px < 4:
            continue

        # Gaussien : κ < 0 sur r < σ√2 → r_eq ≈ σ√2 → σ = r_eq/√2
        r_eq_px = float(np.sqrt(area_px / np.pi))
        sigma_px = max(r_eq_px / np.sqrt(2.0), 1.0)
        sigma_mm = sigma_px * config.gsd_mm_px
        diametre_mm = float(4.0 * sigma_mm)

        kappa_peak = float(patch_c[py, px])
        # κ_pic = −2 A / σ²  →  A = −κ_pic · σ² / 2
        profondeur_mm = float(abs(kappa_peak) * sigma_mm**2 / 2.0)

        ry, rx = np.nonzero(mask)
        by0, by1 = int(ry.min()) + y0, int(ry.max()) + y0 + 1
        bx0, bx1 = int(rx.min()) + x0, int(rx.max()) + x0 + 1
        box_exploitable = exploitable[by0:by1, bx0:bx1]
        q_frac = float(box_exploitable.mean()) if box_exploitable.size else 0.0

        score = _score_zone(diametre_mm, profondeur_mm, q_frac, config)
        confirmee = (
            score >= config.score_confirmation
            and diametre_mm >= 0.75 * config.diametre_ref_mm
            and profondeur_mm >= 0.75 * config.profondeur_ref_mm
        )

        zones.append(
            BumpZone(
                bbox_px=(bx0, by0, bx1 - bx0, by1 - by0),
                profondeur_estimee_mm=profondeur_mm,
                diametre_estime_mm=diametre_mm,
                score=score,
                confirmee_par_deflectometrie=confirmee,
            )
        )

    zones.sort(key=lambda z: z.score, reverse=True)
    return zones

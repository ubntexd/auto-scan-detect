"""Opérations numpy internes (aucune dépendance hors numpy)."""

from __future__ import annotations

import numpy as np

DEUX_PI = 2.0 * np.pi


def wrap_pi(a: np.ndarray) -> np.ndarray:
    """Replie des différences de phase dans ]-pi, pi]."""
    return a - DEUX_PI * np.round(a / DEUX_PI)


def unwrap_2d(phase: np.ndarray, axis: int) -> np.ndarray:
    """Dépliement 2D simple : dépliement 1D le long de `axis` (cumul des
    différences repliées, en float32 pour la bande passante mémoire), puis
    alignement des lignes via le dépliement de leur premier échantillon.

    Suffisant pour des surfaces lisses dont les sauts de phase par pixel
    restent < pi ; les zones NON_EXPLOITABLE peuvent introduire des
    décalages de 2·pi locaux (limite documentée dans QUESTIONS.md).
    """
    p = phase.astype(np.float32, copy=False)
    d = wrap_pi(np.diff(p, axis=axis))
    u = np.empty(p.shape, dtype=np.float32)
    if axis == 1:
        u[:, :1] = p[:, :1]
        np.cumsum(d, axis=1, out=u[:, 1:])
        u[:, 1:] += p[:, :1]
    else:
        u[:1, :] = p[:1, :]
        np.cumsum(d, axis=0, out=u[1:, :])
        u[1:, :] += p[:1, :]
    # Alignement inter-lignes (offsets 2·pi entre lignes indépendantes).
    ref = np.take(u, 0, axis=axis).astype(np.float64)
    ref_u = np.unwrap(ref)
    k = np.round((ref - ref_u) / DEUX_PI).astype(np.float32)
    if axis == 1:
        u -= np.float32(DEUX_PI) * k[:, None]
    else:
        u -= np.float32(DEUX_PI) * k[None, :]
    return u


def ajuste_plan(carte: np.ndarray, valide: np.ndarray, pas: int = 8) -> np.ndarray:
    """Ajuste un plan a + b·x + c·y aux moindres carrés sur les pixels
    valides (sous-échantillonnés d'un pas `pas`) et le renvoie évalué sur
    toute la grille.

    `pas` est un défaut purement NUMÉRIQUE (pas une grandeur géométrique) :
    l'ajustement d'un plan (3 paramètres) sur ~H·W/64 points reste
    massivement surdéterminé — pas=8 réduit d'un facteur 64 le coût du
    lstsq à 4096×3072 (~200 k points au lieu de 12,6 M) sans effet mesurable
    sur les coefficients, le plan étant une tendance grande échelle.
    """
    h, w = carte.shape
    sub = carte[::pas, ::pas]
    vs = valide[::pas, ::pas]
    yy, xx = np.nonzero(vs)
    if yy.size < 3:  # dégénéré : pas de détrending possible
        return np.zeros_like(carte, dtype=np.float64)
    a = np.stack(
        [np.ones(xx.size), xx.astype(np.float64), yy.astype(np.float64)], axis=1
    )
    coef, *_ = np.linalg.lstsq(a, sub[yy, xx].astype(np.float64), rcond=None)
    x_full = np.arange(w, dtype=np.float64) / pas
    y_full = np.arange(h, dtype=np.float64) / pas
    return coef[0] + coef[1] * x_full[None, :] + coef[2] * y_full[:, None]


def somme_boite(a: np.ndarray, k: int) -> np.ndarray:
    """Somme glissante k×k (bords tronqués), par décalages accumulés en
    float32 (rapide pour k petit)."""
    h, w = a.shape
    r = k // 2
    tampon = np.zeros((h + 2 * r, w + 2 * r), dtype=np.float32)
    tampon[r : r + h, r : r + w] = a
    out = np.zeros((h, w), dtype=np.float32)
    for dy in range(k):
        for dx in range(k):
            out += tampon[dy : dy + h, dx : dx + w]
    return out


def moyenne_boite_masquee(
    carte: np.ndarray, valide: np.ndarray, k: int
) -> np.ndarray:
    """Moyenne glissante k×k restreinte aux pixels valides (float32)."""
    if k <= 1:
        return np.where(valide, carte, 0.0).astype(np.float32)
    s = somme_boite(np.where(valide, carte, 0.0).astype(np.float32), k)
    n = somme_boite(valide.astype(np.float32), k)
    return np.divide(s, n, out=np.zeros_like(s), where=n > 0)


def dilate(masque: np.ndarray, rayon: int) -> np.ndarray:
    """Dilatation binaire par un carré (2·rayon+1)², via décalages."""
    out = masque.copy()
    for _ in range(rayon):
        m = out.copy()
        out[1:, :] |= m[:-1, :]
        out[:-1, :] |= m[1:, :]
        out[:, 1:] |= m[:, :-1]
        out[:, :-1] |= m[:, 1:]
        out[1:, 1:] |= m[:-1, :-1]
        out[1:, :-1] |= m[:-1, 1:]
        out[:-1, 1:] |= m[1:, :-1]
        out[:-1, :-1] |= m[1:, 1:]
    return out


def composantes_connexes(masque: np.ndarray) -> list[np.ndarray]:
    """Composantes 8-connexes d'un masque binaire creux.

    Renvoie une liste de tableaux (n_i, 2) de coordonnées (y, x).
    Parcours en profondeur en Python : prévu pour des masques dont le
    nombre de pixels vrais est faible (candidats après seuillage).
    """
    h, w = masque.shape
    ys, xs = np.nonzero(masque)
    vus = np.zeros_like(masque, dtype=bool)
    comps: list[np.ndarray] = []
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if vus[y0, x0]:
            continue
        pile = [(y0, x0)]
        vus[y0, x0] = True
        comp: list[tuple[int, int]] = []
        while pile:
            cy, cx = pile.pop()
            comp.append((cy, cx))
            for dy in (-1, 0, 1):
                ny = cy + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = cx + dx
                    if nx < 0 or nx >= w or (dy == 0 and dx == 0):
                        continue
                    if masque[ny, nx] and not vus[ny, nx]:
                        vus[ny, nx] = True
                        pile.append((ny, nx))
        comps.append(np.asarray(comp, dtype=np.int64))
    return comps


def remplissage_depuis(
    masque: np.ndarray, graines: np.ndarray
) -> np.ndarray:
    """Pixels de `masque` 8-connexes à au moins une graine (y, x).

    Renvoie un tableau (n, 2) de coordonnées (y, x)."""
    h, w = masque.shape
    vus = np.zeros_like(masque, dtype=bool)
    pile: list[tuple[int, int]] = []
    for y, x in graines.tolist():
        if masque[y, x] and not vus[y, x]:
            vus[y, x] = True
            pile.append((y, x))
    zone: list[tuple[int, int]] = []
    while pile:
        cy, cx = pile.pop()
        zone.append((cy, cx))
        for dy in (-1, 0, 1):
            ny = cy + dy
            if ny < 0 or ny >= h:
                continue
            for dx in (-1, 0, 1):
                nx = cx + dx
                if nx < 0 or nx >= w or (dy == 0 and dx == 0):
                    continue
                if masque[ny, nx] and not vus[ny, nx]:
                    vus[ny, nx] = True
                    pile.append((ny, nx))
    return np.asarray(zone, dtype=np.int64)

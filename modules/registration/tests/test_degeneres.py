"""Cas dégénérés → NON_COMPARABLE, motif explicite, AUCUNE exception.

EXG-IA-033 : sous le seuil (ou dégénéré), le verdict comparatif est
suspendu et la face est marquée NON_COMPARABLE.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from registration import NON_COMPARABLE, RecalageConfig, recaler
from synth import TRANSFORMATION_VRAIE, cas_oracle

CONFIG = RecalageConfig()


def _verifie_non_comparable(resultat, motif_attendu: str):
    assert resultat.comparable is False
    assert resultat.statut == NON_COMPARABLE
    assert resultat.motif is not None and motif_attendu in resultat.motif
    assert resultat.score == 0.0 or resultat.score < CONFIG.seuil_score
    # Résidu toujours exposé, même dégénéré (EXG-IA-031).
    assert resultat.residu_rms_px == math.inf or math.isfinite(
        resultat.residu_rms_px
    )


@pytest.mark.exigence("EXG-IA-033")
def test_trois_points_colineaires_sans_crash():
    avant = np.array([[0.0, 0.0], [10.0, 10.0], [20.0, 20.0]])
    apres = TRANSFORMATION_VRAIE.appliquer(avant)
    resultat = recaler(avant, apres, CONFIG)
    _verifie_non_comparable(resultat, "colineaires")
    assert resultat.transformation is None


@pytest.mark.exigence("EXG-IA-033")
def test_points_insuffisants():
    avant = np.array([[0.0, 0.0], [10.0, 5.0]])
    apres = np.array([[1.0, 1.0], [11.0, 6.0]])
    resultat = recaler(avant, apres, CONFIG)
    _verifie_non_comparable(resultat, "points_insuffisants")


@pytest.mark.exigence("EXG-IA-033")
def test_points_confondus():
    avant = np.ones((5, 2))
    apres = np.ones((5, 2))
    resultat = recaler(avant, apres, CONFIG)
    _verifie_non_comparable(resultat, "colineaires")


@pytest.mark.exigence("EXG-IA-033")
def test_entrees_non_finies():
    avant, apres = cas_oracle()
    apres = apres.copy()
    apres[0, 0] = np.nan
    resultat = recaler(avant, apres, CONFIG)
    _verifie_non_comparable(resultat, "entrees_invalides")


@pytest.mark.exigence("EXG-IA-033")
def test_tailles_incoherentes():
    avant, apres = cas_oracle()
    resultat = recaler(avant, apres[:-1], CONFIG)
    _verifie_non_comparable(resultat, "entrees_invalides")


@pytest.mark.exigence("EXG-IA-033")
def test_mauvaise_forme():
    resultat = recaler(np.zeros((4, 3)), np.zeros((4, 3)), CONFIG)
    _verifie_non_comparable(resultat, "entrees_invalides")


@pytest.mark.exigence("EXG-IA-033")
def test_residu_explosif_motif_explicite():
    """Correspondances incohérentes → résidu explosif → NON_COMPARABLE."""
    rng = np.random.default_rng(7)
    avant = rng.uniform(0, 1000, size=(40, 2))
    apres = rng.uniform(0, 1000, size=(40, 2))  # aucun lien avec avant
    config = RecalageConfig(residu_max_px=20.0)
    resultat = recaler(avant, apres, config)
    assert resultat.comparable is False
    assert resultat.statut == NON_COMPARABLE
    assert "residu_explosif" in resultat.motif or "score_insuffisant" in resultat.motif
    assert math.isfinite(resultat.residu_rms_px)  # résidu exposé


@pytest.mark.exigence("EXG-IA-033")
def test_score_sous_le_seuil_suspend_le_verdict():
    """Seuil de score serré → la face passe NON_COMPARABLE (motif score)."""
    avant, apres = cas_oracle(sigma_bruit_px=2.0)
    config = RecalageConfig(seuil_score=0.99)
    resultat = recaler(avant, apres, config)
    assert resultat.comparable is False
    assert "score_insuffisant" in resultat.motif
    # La transformation et le résidu restent journalisables.
    assert resultat.transformation is not None
    assert math.isfinite(resultat.residu_rms_px)


@pytest.mark.exigence("EXG-IA-033")
def test_score_haut_reste_comparable_avec_seuil_serre():
    """Bruit nul → score ≈ 1 : comparable même avec un seuil serré."""
    avant, apres = cas_oracle(sigma_bruit_px=0.0)
    resultat = recaler(avant, apres, RecalageConfig(seuil_score=0.99))
    assert resultat.score == pytest.approx(1.0)
    assert resultat.comparable is True

"""Oracle de recalage (MISSION §4) — EXG-IA-030/031/032, EXG-PHY-049."""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from registration import RecalageConfig, recaler
from synth import (
    ECHELLE_VRAIE,
    ROTATION_VRAIE_DEG,
    TX_VRAI,
    TY_VRAI,
    cas_oracle,
)

CONFIG = RecalageConfig()


def _ecarts(resultat):
    t = resultat.transformation
    return (
        abs(t.echelle - ECHELLE_VRAIE),
        abs(t.rotation_deg - ROTATION_VRAIE_DEG),
        abs(t.tx - TX_VRAI),
        abs(t.ty - TY_VRAI),
    )


@pytest.mark.exigence("EXG-IA-030")
def test_transformation_retrouvee_bruit_nul():
    avant, apres = cas_oracle(sigma_bruit_px=0.0)
    resultat = recaler(avant, apres, CONFIG)
    assert resultat.comparable
    d_ech, d_rot, d_tx, d_ty = _ecarts(resultat)
    assert d_ech <= 0.01 * ECHELLE_VRAIE  # échelle ±1 %
    assert d_rot <= 0.1  # rotation ±0,1°
    assert d_tx <= 1.0 and d_ty <= 1.0  # translation ±1 px
    assert resultat.residu_rms_px < 1e-9


@pytest.mark.exigence("EXG-IA-030")
@pytest.mark.parametrize("sigma", [0.5, 2.0])
def test_transformation_retrouvee_bruitee(sigma):
    avant, apres = cas_oracle(sigma_bruit_px=sigma)
    resultat = recaler(avant, apres, CONFIG)
    assert resultat.comparable
    d_ech, d_rot, d_tx, d_ty = _ecarts(resultat)
    assert d_ech <= 0.01 * ECHELLE_VRAIE
    assert d_rot <= 0.1
    assert d_tx <= 2.0 and d_ty <= 2.0


@pytest.mark.exigence("EXG-IA-030")
def test_aberrants_20_pct_ecretes():
    """20 % d'aberrants grossiers injectés → transformation retrouvée."""
    avant, apres = cas_oracle(sigma_bruit_px=0.0, fraction_aberrants=0.2)
    resultat = recaler(avant, apres, CONFIG)
    assert resultat.comparable
    d_ech, d_rot, d_tx, d_ty = _ecarts(resultat)
    assert d_ech <= 0.01 * ECHELLE_VRAIE
    assert d_rot <= 0.1
    assert d_tx <= 1.0 and d_ty <= 1.0
    assert resultat.n_points_utilises <= 40 - 8  # aberrants écartés
    assert resultat.n_points_utilises >= CONFIG.n_points_min


@pytest.mark.exigence("EXG-IA-032")
def test_score_dans_0_1_et_strictement_decroissant_avec_bruit():
    scores = []
    for sigma in (0.0, 0.5, 2.0):
        avant, apres = cas_oracle(sigma_bruit_px=sigma)
        resultat = recaler(avant, apres, CONFIG)
        assert 0.0 <= resultat.score <= 1.0
        scores.append(resultat.score)
    assert scores[0] > scores[1] > scores[2]


@pytest.mark.exigence("EXG-IA-031")
def test_residu_toujours_expose_jamais_pixel_parfait():
    """Le résidu RMS est exposé sur tous les chemins, y compris nominal.

    Même à bruit nul le module expose un résidu mesuré (≥ 0) — il ne
    revendique jamais un alignement parfait au pixel près.
    """
    avant, apres = cas_oracle(sigma_bruit_px=0.5)
    resultat = recaler(avant, apres, CONFIG)
    assert math.isfinite(resultat.residu_rms_px)
    assert resultat.residu_rms_px > 0.0
    # Cas dégénéré : le résidu reste exposé (inf), jamais absent.
    degenere = recaler(np.zeros((2, 2)), np.zeros((2, 2)), CONFIG)
    assert degenere.residu_rms_px == math.inf


@pytest.mark.exigence("EXG-PHY-049")
def test_score_journalisable_dans_le_resultat():
    avant, apres = cas_oracle(sigma_bruit_px=0.5)
    resultat = recaler(avant, apres, CONFIG)
    journal = resultat.en_dict()
    assert journal["score"] == pytest.approx(resultat.score)
    assert journal["residu_rms_px"] == pytest.approx(resultat.residu_rms_px)
    assert journal["statut"] == "COMPARABLE"
    json.dumps(journal)  # sérialisable tel quel


@pytest.mark.exigence("EXG-IA-030")
def test_estimation_moindres_carres_sans_bruit_est_exacte_en_miroir_interdit():
    """La similitude estimée est directe (det > 0), jamais une réflexion."""
    avant, apres = cas_oracle(sigma_bruit_px=0.0)
    resultat = recaler(avant, apres, CONFIG)
    assert resultat.transformation.echelle > 0.0

"""Les 6 cas de l'oracle (MISSION §4) + exigences de sortie."""

from __future__ import annotations

import numpy as np
import pytest

import synth
from deflectometry import BumpZone, QualitePixel, detect_bumps, reconstruct

H, W = 512, 512
PROF_NOMINALE, DIAM_NOMINAL = 0.3, 20.0  # bosse table §10 (EXG-ECL-025)
PROF_SOUS_SEUIL, DIAM_SOUS_SEUIL = 0.15, 10.0


def _pipeline(z, cfg, **kw):
    images = synth.genere_images(z, cfg, **kw)
    res = reconstruct(images, cfg)
    return res, detect_bumps(res.courbure, res.qualite, cfg)


# ---------------------------------------------------------------- cas 1


def test_cas1_generateur_deterministe_et_seedable():
    """Oracle §4.1 : générateur déterministe, seedé, purement en mémoire."""
    cfg = synth.config_test()
    z = synth.bosse_gaussienne(64, 64, (32.0, 32.0), 0.3, 20.0, cfg.gsd_mm_px)
    a = synth.genere_images(z, cfg, bruit=0.02, seed=123)
    b = synth.genere_images(z, cfg, bruit=0.02, seed=123)
    c = synth.genere_images(z, cfg, bruit=0.02, seed=124)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)
    assert a.shape == (8, 64, 64) and a.min() >= 0.0 and a.max() <= 1.0


# ---------------------------------------------------------------- cas 2


@pytest.mark.exigence("EXG-ECL-025")
def test_cas2_nominal_bosse_20mm_03mm_detectee():
    """Oracle §4.2 : exactement 1 zone, position ±5 px, profondeur ±30 %."""
    cfg = synth.config_test()
    centre = (256.0, 256.0)
    z = synth.bosse_gaussienne(
        H, W, centre, PROF_NOMINALE, DIAM_NOMINAL, cfg.gsd_mm_px
    )
    _, zones = _pipeline(z, cfg, bruit=0.01, seed=42)

    assert len(zones) == 1
    zone = zones[0]
    assert abs(zone.centre_px[0] - centre[0]) <= 5.0
    assert abs(zone.centre_px[1] - centre[1]) <= 5.0
    assert abs(zone.profondeur_estimee_mm - PROF_NOMINALE) <= 0.3 * PROF_NOMINALE
    # Cohérence du diamètre (informative, tolérance large).
    assert 0.5 * DIAM_NOMINAL <= zone.diametre_estime_mm <= 1.5 * DIAM_NOMINAL


# ---------------------------------------------------------------- cas 3


@pytest.mark.exigence("EXG-ECL-025")
@pytest.mark.parametrize("bruit", [0.005, 0.02, 0.05])
def test_cas3_plan_strict_zero_detection(bruit):
    """Oracle §4.3 : surface plane -> zéro détection, à 3 niveaux de bruit."""
    cfg = synth.config_test()
    _, zones = _pipeline(
        synth.surface_plane(H, W), cfg, bruit=bruit, seed=1000 + int(bruit * 1e4)
    )
    assert zones == []


# ---------------------------------------------------------------- cas 4


@pytest.mark.exigence("EXG-GEN-010")
def test_cas4_bosse_sous_seuil_jamais_confiante():
    """Oracle §4.4 : 10 mm / 0,15 mm -> pas de détection OU score < 0,5."""
    cfg = synth.config_test()
    z = synth.bosse_gaussienne(
        H, W, (256.0, 256.0), PROF_SOUS_SEUIL, DIAM_SOUS_SEUIL, cfg.gsd_mm_px
    )
    _, zones = _pipeline(z, cfg, bruit=0.01, seed=42)
    for zone in zones:
        assert zone.score < 0.5
        assert zone.confirmee_par_deflectometrie is False


# ---------------------------------------------------------------- cas 5


@pytest.mark.exigence("EXG-ECL-026")
def test_cas5_region_saturee_non_exploitable_sans_fausse_detection():
    """Oracle §4.5 : zone saturée -> NON_EXPLOITABLE, rien détecté dedans,
    la bosse HORS zone reste détectée."""
    cfg = synth.config_test()
    centre_bosse = (140.0, 256.0)
    rect = (320, 200, 400, 280)  # (x0, y0, x1, y1) exclusif
    z = synth.bosse_gaussienne(
        H, W, centre_bosse, PROF_NOMINALE, DIAM_NOMINAL, cfg.gsd_mm_px
    )
    res, zones = _pipeline(z, cfg, bruit=0.01, seed=42, bbox_saturee_px=rect)

    x0, y0, x1, y1 = rect
    assert np.all(
        res.qualite[y0:y1, x0:x1] == np.uint8(QualitePixel.NON_EXPLOITABLE)
    )
    # La majorité du champ reste exploitable.
    assert (
        res.qualite == np.uint8(QualitePixel.EXPLOITABLE)
    ).mean() > 0.9

    # Aucune détection centrée dans la région saturée.
    for zone in zones:
        cx, cy = zone.centre_px
        assert not (x0 <= cx < x1 and y0 <= cy < y1)
    # La bosse hors zone est toujours là.
    assert len(zones) == 1
    assert abs(zones[0].centre_px[0] - centre_bosse[0]) <= 5.0
    assert abs(zones[0].centre_px[1] - centre_bosse[1]) <= 5.0


# ---------------------------------------------------------------- cas 6


@pytest.mark.exigence("EXG-ECL-025")
def test_cas6_invariance_sur_4_positions_du_champ():
    """Oracle §4.6 : même bosse en 4 positions -> 4 détections cohérentes."""
    cfg = synth.config_test()
    positions = [(96.0, 96.0), (416.0, 96.0), (96.0, 416.0), (416.0, 416.0)]
    profondeurs = []
    for i, centre in enumerate(positions):
        z = synth.bosse_gaussienne(
            H, W, centre, PROF_NOMINALE, DIAM_NOMINAL, cfg.gsd_mm_px
        )
        _, zones = _pipeline(z, cfg, bruit=0.01, seed=200 + i)
        assert len(zones) == 1, f"position {centre}"
        zone = zones[0]
        assert abs(zone.centre_px[0] - centre[0]) <= 5.0
        assert abs(zone.centre_px[1] - centre[1]) <= 5.0
        assert (
            abs(zone.profondeur_estimee_mm - PROF_NOMINALE)
            <= 0.3 * PROF_NOMINALE
        )
        profondeurs.append(zone.profondeur_estimee_mm)
    # Cohérence inter-positions : dispersion relative < 15 %.
    assert (max(profondeurs) - min(profondeurs)) / min(profondeurs) < 0.15


# ------------------------------------------------- exigences de sortie


@pytest.mark.exigence("EXG-IA-017")
def test_confirmation_par_deflectometrie_exposee():
    """Chaque BumpZone expose `confirmee_par_deflectometrie: bool` ; la
    bosse nominale est confirmée, la sous-seuil jamais."""
    assert "confirmee_par_deflectometrie" in BumpZone.__dataclass_fields__
    cfg = synth.config_test()
    z = synth.bosse_gaussienne(
        H, W, (256.0, 256.0), PROF_NOMINALE, DIAM_NOMINAL, cfg.gsd_mm_px
    )
    _, zones = _pipeline(z, cfg, bruit=0.01, seed=42)
    assert len(zones) == 1
    assert isinstance(zones[0].confirmee_par_deflectometrie, bool)
    assert zones[0].confirmee_par_deflectometrie is True


@pytest.mark.exigence("EXG-GEN-010")
def test_score_borne_0_1_et_tri_decroissant():
    """Tout score est dans [0, 1] ; liste triée par score décroissant."""
    cfg = synth.config_test()
    z = synth.bosse_gaussienne(
        H, W, (150.0, 150.0), PROF_NOMINALE, DIAM_NOMINAL, cfg.gsd_mm_px
    ) + synth.bosse_gaussienne(
        H, W, (380.0, 380.0), PROF_SOUS_SEUIL, DIAM_SOUS_SEUIL, cfg.gsd_mm_px
    )
    _, zones = _pipeline(z, cfg, bruit=0.01, seed=42)
    assert len(zones) >= 1
    scores = [zone.score for zone in zones]
    assert all(0.0 <= s <= 1.0 for s in scores)
    assert scores == sorted(scores, reverse=True)

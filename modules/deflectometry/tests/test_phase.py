"""Tests de la reconstruction : 4-buckets, orientations H/V, chaîne
phase -> pente -> courbure."""

from __future__ import annotations

import inspect

import numpy as np
import pytest

import synth
from deflectometry import DeflectoConfig, QualitePixel, detect_bumps, reconstruct


def _wrap(a: np.ndarray) -> np.ndarray:
    return a - 2.0 * np.pi * np.round(a / (2.0 * np.pi))


@pytest.mark.exigence("EXG-ECL-021")
def test_quatre_buckets_retrouve_phase_et_modulation_connues():
    """Signal synthétique connu : I_k = A + B·cos(phi + k·pi/2)."""
    h, w = 64, 96
    rng = np.random.default_rng(7)
    # Phase arbitraire lisse + amplitude/offset connus.
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    phi = 0.05 * xx + 0.03 * yy + 1.2 * np.sin(xx / 17.0) * np.cos(yy / 11.0)
    amp, off = 0.35, 0.5
    images = np.empty((8, h, w))
    for k in range(4):
        images[k] = off + amp * np.cos(phi + k * np.pi / 2.0)
        images[4 + k] = off + amp * np.cos(phi + k * np.pi / 2.0)
    cfg = synth.config_test()
    res = reconstruct(images, cfg)

    ecart = _wrap(res.phase_h.astype(np.float64) - phi)
    assert np.max(np.abs(ecart)) < 1e-3
    assert np.allclose(res.modulation, amp, atol=1e-3)
    del rng  # rng non utilisé : phase analytique


@pytest.mark.exigence("EXG-ECL-021")
def test_quatre_buckets_sur_generateur_plan():
    """Sur une surface plane, la phase H est la porteuse attendue."""
    cfg = synth.config_test()
    h, w = 128, 128
    images = synth.genere_images(synth.surface_plane(h, w), cfg)
    res = reconstruct(images, cfg)
    x_mm = np.arange(w, dtype=np.float64)[None, :] * cfg.gsd_mm_px
    phi_attendue = 2.0 * np.pi / cfg.periode_motif_mm * x_mm
    ecart = _wrap(res.phase_h.astype(np.float64) - phi_attendue)
    assert np.max(np.abs(ecart)) < 1e-3


@pytest.mark.exigence("EXG-ECL-022")
def test_orientations_h_et_v_traitees_et_combinees():
    """z = a·x² n'est visible que dans H, z = b·y² que dans V ; la
    courbure combinée retrouve le laplacien a + b via les DEUX orientations."""
    cfg = synth.config_test()
    h, w = 160, 160
    gsd = cfg.gsd_mm_px
    x_mm = (np.arange(w, dtype=np.float64)[None, :] - w / 2) * gsd
    y_mm = (np.arange(h, dtype=np.float64)[:, None] - h / 2) * gsd
    a, b = 4.0e-5, 2.5e-5  # mm^-1 / 2 : z_xx = 2a, z_yy = 2b

    # Surface variant uniquement en x : signal dans H, V reste une porteuse.
    res_x = reconstruct(
        synth.genere_images(a * x_mm**2 + 0.0 * y_mm, cfg), cfg
    )
    interieur = np.s_[8:-8, 8:-8]
    assert np.allclose(res_x.courbure[interieur], 2 * a, rtol=0.05)
    y_ramp = 2.0 * np.pi / cfg.periode_motif_mm * (
        np.arange(h, dtype=np.float64)[:, None] * gsd
    )
    ecart_v = _wrap(res_x.phase_v.astype(np.float64) - y_ramp)
    assert np.max(np.abs(ecart_v)) < 1e-3  # V = porteuse pure

    # Surface variant uniquement en y : signal dans V.
    res_y = reconstruct(
        synth.genere_images(b * y_mm**2 + 0.0 * x_mm, cfg), cfg
    )
    assert np.allclose(res_y.courbure[interieur], 2 * b, rtol=0.05)

    # Surface combinée : les deux orientations contribuent.
    res_xy = reconstruct(
        synth.genere_images(a * x_mm**2 + b * y_mm**2, cfg), cfg
    )
    assert np.allclose(res_xy.courbure[interieur], 2 * a + 2 * b, rtol=0.05)


@pytest.mark.exigence("EXG-ECL-023")
def test_chaine_phase_pente_courbure_coherente_avec_analytique():
    """La pente et la courbure reconstruites collent aux dérivées
    analytiques de la surface synthétique (bosse nominale, sans bruit)."""
    cfg = synth.config_test()
    h, w = 256, 256
    prof, diam = 0.3, 20.0
    z = synth.bosse_gaussienne(h, w, (128.0, 128.0), prof, diam, cfg.gsd_mm_px)
    res = reconstruct(synth.genere_images(z, cfg), cfg)

    s_y, s_x = np.gradient(z, cfg.gsd_mm_px, cfg.gsd_mm_px)
    assert np.max(np.abs(res.pente_x.astype(np.float64) - s_x)) < 5e-3
    assert np.max(np.abs(res.pente_y.astype(np.float64) - s_y)) < 5e-3

    z_xx = np.gradient(s_x, cfg.gsd_mm_px, axis=1)
    z_yy = np.gradient(s_y, cfg.gsd_mm_px, axis=0)
    laplacien = z_xx + z_yy
    interieur = np.s_[2:-2, 2:-2]
    assert (
        np.max(np.abs(res.courbure.astype(np.float64) - laplacien)[interieur])
        < 0.01
    )


@pytest.mark.exigence("EXG-ECL-023")
def test_detect_bumps_ne_lit_que_courbure_et_qualite():
    """Contrat d'API : detect_bumps(courbure, qualite, config) — jamais
    l'image brute (EXG-ECL-023)."""
    params = list(inspect.signature(detect_bumps).parameters)
    assert params == ["courbure", "qualite", "config"]

    # Et fonctionne sur des tableaux nus, sans aucune image.
    courbure = np.zeros((32, 32))
    qualite = np.full((32, 32), QualitePixel.EXPLOITABLE, dtype=np.uint8)
    assert detect_bumps(courbure, qualite, synth.config_test()) == []


def test_validation_entrees():
    cfg = synth.config_test()
    with pytest.raises(ValueError):
        reconstruct(np.zeros((7, 16, 16)), cfg)
    with pytest.raises(ValueError):
        DeflectoConfig(
            gsd_mm_px=0.5,
            periode_motif_mm=41.0,  # > 40 mm interdit (EXG-ECL-020)
            distance_surface_panneau_mm=100.0,
            distance_surface_camera_mm=1500.0,
        )
    with pytest.raises(ValueError):
        detect_bumps(
            np.zeros((8, 8)), np.zeros((9, 9), dtype=np.uint8), cfg
        )

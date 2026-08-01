"""EXG-CYC-013 : résolution binnée 4096×3072, budget temps et mémoire."""

from __future__ import annotations

import resource
import time

import pytest

import synth
from deflectometry import detect_bumps, reconstruct

LARGEUR, HAUTEUR = 4096, 3072  # résolution binnée (EXG-CYC-013)
BUDGET_S = 10.0  # MISSION §5
BUDGET_MEMOIRE_KO = 2 * 1024 * 1024  # < 2 Go par appel (EXG-CYC-013)


@pytest.mark.exigence("EXG-CYC-013")
def test_pleine_resolution_temps_et_memoire():
    cfg = synth.config_test()
    centre = (LARGEUR / 2.0, HAUTEUR / 2.0)
    z = synth.bosse_gaussienne(
        HAUTEUR, LARGEUR, centre, 0.3, 20.0, cfg.gsd_mm_px
    )
    images = synth.genere_images(z, cfg, bruit=0.005, seed=42)
    del z

    debut = time.perf_counter()
    res = reconstruct(images, cfg)
    zones = detect_bumps(res.courbure, res.qualite, cfg)
    duree = time.perf_counter() - debut

    assert duree < BUDGET_S, f"reconstruct+detect_bumps : {duree:.2f} s"
    pic_ko = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert pic_ko < BUDGET_MEMOIRE_KO, f"pic mémoire : {pic_ko / 1024:.0f} Mo"

    assert len(zones) == 1
    assert abs(zones[0].centre_px[0] - centre[0]) <= 5.0
    assert abs(zones[0].centre_px[1] - centre[1]) <= 5.0
    print(f"\n4096x3072 : reconstruct+detect = {duree:.2f} s, "
          f"pic RSS = {pic_ko / 1024:.0f} Mo")

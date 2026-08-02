"""Appariement au niveau ZONE — jamais au pixel (EXG-IA-034)."""

from __future__ import annotations

import pytest

from registration import (
    RecalageConfig,
    TransformationSimilitude,
    Zone,
    comparer_zones,
)
from synth import TRANSFORMATION_VRAIE

CONFIG = RecalageConfig()

IDENTITE = TransformationSimilitude(
    echelle=1.0, rotation_rad=0.0, tx=0.0, ty=0.0
)


def _zones_apres_depuis(zones_avant, decalage_px=0.0):
    """Zones après = centres avant transformés (cas construit)."""
    centres = TRANSFORMATION_VRAIE.appliquer(
        [[z.centre_x_px, z.centre_y_px] for z in zones_avant]
    )
    return [
        Zone(f"AP-{z.identifiant}", float(c[0]) + decalage_px, float(c[1]))
        for z, c in zip(zones_avant, centres)
    ]


ZONES_AVANT = [
    Zone("portiere_avg", 120.0, 340.0),
    Zone("optique_avd", 820.0, 210.0),
    Zone("roue_arg", 260.0, 760.0),
    Zone("poignee_avd", 640.0, 400.0),
]


@pytest.mark.exigence("EXG-IA-034")
def test_appariement_exact_cas_construit():
    zones_apres = _zones_apres_depuis(ZONES_AVANT)
    appariement = comparer_zones(
        ZONES_AVANT, zones_apres, TRANSFORMATION_VRAIE, CONFIG
    )
    assert len(appariement.paires) == len(ZONES_AVANT)
    assert appariement.orphelines_avant == ()
    assert appariement.orphelines_apres == ()
    for paire in appariement.paires:
        assert paire.id_apres == f"AP-{paire.id_avant}"
        assert paire.distance_mm < 1e-6


@pytest.mark.exigence("EXG-IA-034")
def test_zone_orpheline_detectee():
    """Une zone après sans vis-à-vis (et une avant disparue) → orphelines."""
    zones_apres = _zones_apres_depuis(ZONES_AVANT[:-1])  # poignee_avd disparue
    zones_apres.append(Zone("AP-salissure_nouvelle", 55.0, 55.0))
    appariement = comparer_zones(
        ZONES_AVANT, zones_apres, TRANSFORMATION_VRAIE, CONFIG
    )
    assert len(appariement.paires) == 3
    assert appariement.orphelines_avant == ("poignee_avd",)
    assert appariement.orphelines_apres == ("AP-salissure_nouvelle",)


@pytest.mark.exigence("EXG-IA-034")
def test_distance_au_dela_du_seuil_ne_s_apparie_pas():
    """Le seuil est en mm au niveau zone : au-delà, pas d'appariement."""
    seuil_px = CONFIG.seuil_appariement_mm / CONFIG.mm_par_px
    zone_avant = [Zone("Z1", 100.0, 100.0)]
    zone_apres = [Zone("Z2", 100.0 + seuil_px + 1.0, 100.0)]
    appariement = comparer_zones(zone_avant, zone_apres, IDENTITE, CONFIG)
    assert appariement.paires == ()
    assert appariement.orphelines_avant == ("Z1",)
    assert appariement.orphelines_apres == ("Z2",)


@pytest.mark.exigence("EXG-IA-034")
def test_chaque_zone_appariee_au_plus_une_fois():
    zone_avant = [Zone("A1", 100.0, 100.0), Zone("A2", 103.0, 100.0)]
    zone_apres = [Zone("B1", 101.0, 100.0)]
    appariement = comparer_zones(zone_avant, zone_apres, IDENTITE, CONFIG)
    assert len(appariement.paires) == 1
    assert appariement.paires[0].id_avant == "A1"  # la plus proche gagne
    assert appariement.orphelines_avant == ("A2",)


@pytest.mark.exigence("EXG-IA-034")
def test_config_obligatoire_aucun_seuil_par_defaut_silencieux():
    """Arbitrage gardien : la config versionnée est toujours explicite."""
    zones_apres = _zones_apres_depuis(ZONES_AVANT)
    with pytest.raises(TypeError):
        comparer_zones(ZONES_AVANT, zones_apres, TRANSFORMATION_VRAIE)


@pytest.mark.exigence("EXG-IA-034")
def test_transformation_absente_toutes_orphelines_sans_exception():
    """Face NON_COMPARABLE (transformation None) → aucun appariement."""
    zones_apres = _zones_apres_depuis(ZONES_AVANT)
    appariement = comparer_zones(ZONES_AVANT, zones_apres, None, CONFIG)
    assert appariement.paires == ()
    assert len(appariement.orphelines_avant) == len(ZONES_AVANT)
    assert len(appariement.orphelines_apres) == len(zones_apres)

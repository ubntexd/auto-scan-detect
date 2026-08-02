"""Preuve qu'AUCUN seuil n'est en dur : le même jeu de détections change de
sortie quand la configuration change, seuil par seuil (CONFIG_A vs CONFIG_B).
"""

import pytest

from conftest import CONFIG_A, CONFIG_B, d
from detect_fuse import ClasseAnomalie as C
from detect_fuse import Modalite as M
from detect_fuse import StatutAnomalie as S
from detect_fuse import fusionner

B0 = (0.0, 0.0, 10.0, 10.0)
B_MOYEN = (4.0, 0.0, 14.0, 10.0)  # IoU(B0) ≈ 0.428 : ≥ 0.3 (A), < 0.6 (B)


@pytest.mark.exigence("EXG-IA-015")
def test_plafond_mono_suit_la_config():
    entree = (d(score=0.95),)
    assert fusionner(entree, CONFIG_A).anomalies[0].score_fusionne == pytest.approx(0.6)
    assert fusionner(entree, CONFIG_B).anomalies[0].score_fusionne == pytest.approx(0.45)


@pytest.mark.exigence("EXG-IA-025")
def test_seuil_confiance_suit_la_config():
    entree = (
        d(score=0.6, bbox=B0),
        d(score=0.5, bbox=B0, modalite=M.RASANTE_GAUCHE),
    )  # score fusionné 0.8 dans les deux configs
    assert fusionner(entree, CONFIG_A).anomalies[0].statut is S.DETECTED  # 0.8 ≥ 0.7
    assert fusionner(entree, CONFIG_B).anomalies[0].statut is S.TO_REVIEW  # 0.8 < 0.85


def test_iou_groupe_suit_la_config():
    entree = (d(bbox=B0), d(bbox=B_MOYEN, modalite=M.RASANTE_GAUCHE))
    assert len(fusionner(entree, CONFIG_A).anomalies) == 1  # 0.428 ≥ 0.3
    assert len(fusionner(entree, CONFIG_B).anomalies) == 2  # 0.428 < 0.6


@pytest.mark.exigence("EXG-IA-018")
def test_seuil_rayure_fine_suit_la_config():
    entree = (
        d(classe=C.RAYURE, score=0.95, dim=3.0, bbox=B0),
        d(classe=C.RAYURE, score=0.95, dim=3.0, bbox=B0, modalite=M.RASANTE_GAUCHE),
    )  # 3 mm : large pour A (≥ 2), fine pour B (< 4) ; table : 3 ≥ 0.5 et 3 ≥ 1
    assert fusionner(entree, CONFIG_A).anomalies[0].statut is S.DETECTED
    assert fusionner(entree, CONFIG_B).anomalies[0].statut is S.LOW_CONFIDENCE


@pytest.mark.exigence("EXG-IA-022")
@pytest.mark.exigence("EXG-PHY-050")
def test_table_detectabilite_suit_la_config():
    entree = (
        d(classe=C.TACHE, score=0.95, dim=6.0, bbox=B0),
        d(classe=C.TACHE, score=0.95, dim=6.0, bbox=B0, modalite=M.RASANTE_GAUCHE),
    )  # 6 mm : ≥ 5 (table A) mais < 8 (table B)
    assert fusionner(entree, CONFIG_A).anomalies[0].statut is S.DETECTED
    assert fusionner(entree, CONFIG_B).anomalies[0].statut is S.LOW_CONFIDENCE

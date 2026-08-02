"""EXG-GEN-010 — validation des scores et des grandeurs, partout.

Un score NaN ou hors [0, 1] est une erreur de contrat → ValueError, à la
construction ET en défense en profondeur dans `fusionner`.
"""

import math

import pytest

from conftest import CONFIG_A, TABLE_A, d
from detect_fuse import Bbox, ClasseAnomalie, FusionConfig, fusionner


@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.parametrize(
    "score",
    [float("nan"), -0.001, 1.001, float("inf"), float("-inf"), "0.5", None, True],
    ids=["nan", "negatif", "sup1", "inf", "moins-inf", "chaine", "none", "bool"],
)
def test_score_invalide_leve_valueerror(score):
    with pytest.raises(ValueError):
        d(score=score)


@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.parametrize("score", [0.0, 1.0, 0.5])
def test_score_bornes_acceptees(score):
    assert d(score=score).score == score


@pytest.mark.exigence("EXG-GEN-010")
def test_fusionner_revalide_le_score_en_defense_en_profondeur():
    """Un score corrompu après construction (contournement du gel) est
    intercepté par fusionner — le score est validé PARTOUT."""
    det = d(score=0.5)
    object.__setattr__(det, "score", float("nan"))
    with pytest.raises(ValueError):
        fusionner((det,), CONFIG_A)


@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.parametrize("gsd", [0.0, -0.31, float("nan"), float("inf")])
def test_gsd_invalide_leve_valueerror(gsd):
    with pytest.raises(ValueError):
        d(gsd=gsd)


@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.parametrize("dim", [0.0, -5.0, float("nan"), float("inf")])
def test_dimension_invalide_leve_valueerror(dim):
    with pytest.raises(ValueError):
        d(dim=dim)


@pytest.mark.parametrize(
    "coords",
    [(0, 0, 0, 10), (0, 0, 10, 0), (10, 0, 0, 10), (0, 0, float("nan"), 10)],
    ids=["largeur-nulle", "hauteur-nulle", "inversee", "nan"],
)
def test_bbox_degeneree_leve_valueerror(coords):
    with pytest.raises(ValueError):
        Bbox(*coords)


def test_vue_ciblee_non_bool_leve_valueerror():
    with pytest.raises(ValueError):
        d(ciblee="oui")


def test_entree_non_detection_leve_valueerror():
    with pytest.raises(ValueError):
        fusionner(("pas une detection",), CONFIG_A)


def test_config_de_mauvais_type_leve_valueerror():
    with pytest.raises(ValueError):
        fusionner((), {"seuil_confiance": 0.7})


@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.parametrize(
    "champ, valeur",
    [
        ("iou_groupe", 0.0),
        ("iou_groupe", 1.5),
        ("iou_groupe", float("nan")),
        ("plafond_mono", 0.0),
        ("plafond_mono", 1.1),
        ("plafond_mono", float("nan")),
        ("seuil_rayure_fine_mm", 0.0),
        ("seuil_rayure_fine_mm", -1.0),
        ("seuil_confiance", -0.1),
        ("seuil_confiance", 1.1),
        ("seuil_confiance", float("nan")),
    ],
)
def test_config_seuil_invalide_leve_valueerror(champ, valeur):
    args = dict(
        iou_groupe=0.3,
        plafond_mono=0.6,
        seuil_rayure_fine_mm=2.0,
        table_detectabilite=TABLE_A,
        seuil_confiance=0.7,
    )
    args[champ] = valeur
    with pytest.raises(ValueError):
        FusionConfig(**args)


@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.parametrize(
    "table",
    [
        {"RAYURE": 0.5},  # clé chaîne, pas ClasseAnomalie
        {ClasseAnomalie.RAYURE: 0.0},
        {ClasseAnomalie.RAYURE: float("nan")},
        {ClasseAnomalie.RAYURE: -1.0},
        [("RAYURE", 0.5)],  # pas un Mapping
    ],
    ids=["cle-chaine", "seuil-nul", "seuil-nan", "seuil-negatif", "pas-mapping"],
)
def test_table_detectabilite_invalide_leve_valueerror(table):
    with pytest.raises(ValueError):
        FusionConfig(
            iou_groupe=0.3,
            plafond_mono=0.6,
            seuil_rayure_fine_mm=2.0,
            table_detectabilite=table,
            seuil_confiance=0.7,
        )


def test_config_immuable():
    with pytest.raises(Exception):
        CONFIG_A.plafond_mono = 0.9
    with pytest.raises(TypeError):
        CONFIG_A.table_detectabilite[ClasseAnomalie.RAYURE] = 99.0


def test_iou_symetrique_et_bornee():
    a = Bbox(0, 0, 10, 10)
    b = Bbox(5, 5, 15, 15)
    assert a.iou(b) == pytest.approx(b.iou(a))
    assert 0.0 <= a.iou(b) <= 1.0
    assert a.iou(a) == pytest.approx(1.0)
    assert a.iou(Bbox(20, 20, 30, 30)) == 0.0
    assert not math.isnan(a.iou(b))

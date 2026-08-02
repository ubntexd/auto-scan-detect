"""Contrat de validation des `Pattern` (EXG-ECL-020, EXG-ECL-021) et
parité de `Modalite` avec l'énumération du contrat."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lighting_gateway import (
    Modalite,
    Orientation,
    Pattern,
    PERIODE_MAX_MM,
    structuree,
)

ENUMS_SCHEMA = (
    Path(__file__).resolve().parents[3] / "contracts" / "schemas" / "enums.schema.json"
)


def test_modalite_parite_avec_le_contrat():
    """`Modalite` transcrit exactement $defs.Modalite du contrat."""
    schema = json.loads(ENUMS_SCHEMA.read_text(encoding="utf-8"))
    assert [m.value for m in Modalite] == schema["$defs"]["Modalite"]["enum"]


class TestStructuree:
    @pytest.mark.exigence("EXG-ECL-020")
    def test_periode_41_mm_refusee(self):
        with pytest.raises(ValueError, match="EXG-ECL-020"):
            Pattern(Modalite.STRUCTUREE_H, Orientation.H, 0, 41)

    @pytest.mark.exigence("EXG-ECL-020")
    @pytest.mark.parametrize("periode", [40, 40.0, 0.5, 12.5])
    def test_periode_valide_acceptee(self, periode):
        p = Pattern(Modalite.STRUCTUREE_V, Orientation.V, 3, periode)
        assert p.periode_mm == periode

    @pytest.mark.exigence("EXG-ECL-020")
    @pytest.mark.parametrize("periode", [0, -1, 40.001, 1e9, True])
    def test_periode_hors_bornes_refusee(self, periode):
        with pytest.raises(ValueError):
            Pattern(Modalite.STRUCTUREE_H, Orientation.H, 0, periode)

    @pytest.mark.exigence("EXG-ECL-020")
    def test_periode_manquante_refusee(self):
        with pytest.raises(ValueError, match="periode_mm obligatoire"):
            Pattern(Modalite.STRUCTUREE_H, Orientation.H, 0, None)

    @pytest.mark.exigence("EXG-ECL-021")
    def test_index_phase_manquant_refuse(self):
        with pytest.raises(ValueError, match="index_phase obligatoire"):
            Pattern(Modalite.STRUCTUREE_H, Orientation.H, None, 40)

    @pytest.mark.exigence("EXG-ECL-021")
    @pytest.mark.parametrize("index", [-1, 4, 100, 1.5, True])
    def test_index_phase_hors_0_3_refuse(self, index):
        with pytest.raises(ValueError):
            Pattern(Modalite.STRUCTUREE_V, Orientation.V, index, 40)

    @pytest.mark.exigence("EXG-ECL-021")
    @pytest.mark.parametrize("index", [0, 1, 2, 3])
    def test_les_4_phases_acceptees(self, index):
        assert Pattern(Modalite.STRUCTUREE_H, Orientation.H, index, 40).index_phase == index

    @pytest.mark.exigence("EXG-ECL-022")
    def test_orientation_manquante_refusee(self):
        with pytest.raises(ValueError, match="orientation obligatoire"):
            Pattern(Modalite.STRUCTUREE_H, None, 0, 40)

    @pytest.mark.exigence("EXG-ECL-022")
    @pytest.mark.parametrize(
        ("modalite", "orientation"),
        [(Modalite.STRUCTUREE_H, Orientation.V), (Modalite.STRUCTUREE_V, Orientation.H)],
    )
    def test_orientation_incoherente_refusee(self, modalite, orientation):
        with pytest.raises(ValueError, match="incohérente"):
            Pattern(modalite, orientation, 0, 40)


class TestNonStructuree:
    @pytest.mark.parametrize(
        "modalite",
        [
            Modalite.DIFFUSE_POLARISEE,
            Modalite.RASANTE_GAUCHE,
            Modalite.RASANTE_DROITE,
            Modalite.CONTEXTE,
        ],
    )
    def test_champs_structures_interdits(self, modalite):
        with pytest.raises(ValueError, match="interdit"):
            Pattern(modalite, periode_mm=40)
        with pytest.raises(ValueError, match="interdit"):
            Pattern(modalite, index_phase=0)
        with pytest.raises(ValueError, match="interdit"):
            Pattern(modalite, orientation=Orientation.H)

    @pytest.mark.parametrize(
        "modalite",
        [
            Modalite.DIFFUSE_POLARISEE,
            Modalite.RASANTE_GAUCHE,
            Modalite.RASANTE_DROITE,
            Modalite.CONTEXTE,
        ],
    )
    def test_modalite_seule_acceptee(self, modalite):
        assert Pattern(modalite).modalite is modalite

    def test_modalite_invalide_refusee(self):
        with pytest.raises(ValueError, match="modalite invalide"):
            Pattern("DIFFUSE_POLARISEE")  # chaîne ≠ Modalite


def test_pattern_immuable():
    p = structuree(Orientation.H, 0)
    with pytest.raises(AttributeError):
        p.index_phase = 1


def test_periode_max_est_40_mm():
    """EXG-ECL-020 : borne validée, non paramétrable."""
    assert PERIODE_MAX_MM == 40.0

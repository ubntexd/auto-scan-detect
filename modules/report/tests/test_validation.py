"""Validation des entrées : contrats d'appel stricts, jamais de silence."""

import math

import pytest

from report import AnomalieRapport, DonneesRapport, valider_generation
from conftest import dossier_nominal


@pytest.mark.parametrize("confiance", [-0.1, 1.1, math.nan, "0.5", None, True])
def test_confiance_invalide_refusee(confiance):
    with pytest.raises(ValueError):
        AnomalieRapport(classe="RAYURE", statut="DETECTED", face="AVANT", confiance=confiance)


@pytest.mark.parametrize("dimension", [0.0, -1.0, math.nan, math.inf, "3"])
def test_dimension_invalide_refusee(dimension):
    with pytest.raises(ValueError):
        AnomalieRapport(
            classe="RAYURE", statut="DETECTED", face="AVANT",
            confiance=0.5, dimension_mm=dimension,
        )


@pytest.mark.parametrize(
    "surcharge",
    [
        {"dossier_id": ""},
        {"verdict": ""},
        {"version_regles": ""},
        {"statut_qc_avant": ""},
        {"certifie": "oui"},
        {"complet": 1},
        {"modes_degrades": ["liste"]},
        {"modes_degrades": ("",)},
        {"anomalies": ("pas une anomalie",)},
        {"anomalies": [()]},
        {"table_detectabilite": {"RAYURE": 0.0}},
        {"table_detectabilite": {"RAYURE": -1.0}},
        {"table_detectabilite": {"": 1.0}},
        {"empreinte_sceau": "ABC"},
        {"empreinte_sceau": "Z" * 64},
        {"empreinte_sceau": "AB" * 32},  # majuscules refusées
        {"plaque": ""},
    ],
)
def test_donnees_rapport_invalides_refusees(surcharge):
    with pytest.raises(ValueError):
        dossier_nominal(**surcharge)


def test_table_detectabilite_gelee():
    d = dossier_nominal()
    with pytest.raises(TypeError):
        d.table_detectabilite["RAYURE"] = 99.0


def test_valider_generation_exige_donnees_rapport():
    with pytest.raises(ValueError, match="dossier invalide"):
        valider_generation({"verdict": "CONFORME"})


def test_dossier_nominal_valide():
    d = dossier_nominal()
    valider_generation(d)  # ne lève pas
    assert isinstance(d, DonneesRapport)
    assert d.table_detectabilite["RAYURE"] == 0.5

"""Helpers de test partagés."""

from orchestrator.gardes import ConditionsLavage, Gardes


def conditions_ok(**overrides: bool) -> ConditionsLavage:
    base = dict(
        vehicule_identifie=True,
        scan_avant_exploitable=True,
        calibration_valide=True,
        aucune_anomalie_critique=True,
        score_qualite_ok=True,
        categorie_vehicule_autorisee=True,
    )
    base.update(overrides)
    return ConditionsLavage(**base)


def gardes(**kwargs) -> Gardes:
    data: dict = {"horodatage": "2026-08-01T12:00:00Z"}
    data.update(kwargs)
    return Gardes(**data)

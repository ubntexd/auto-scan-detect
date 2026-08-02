"""Tour 2, point 3 — validation du contrat d'appel sur Anomalie.confiance :
NaN ou hors [0, 1] → ValueError explicite, jamais de silence."""

import math

import pytest

from verdict import Anomalie, ClasseAnomalie, FaceVehicule, StatutAnomalie


def _anomalie(confiance: float) -> Anomalie:
    return Anomalie(
        classe=ClasseAnomalie.RAYURE,
        statut=StatutAnomalie.PRE_EXISTING,
        face=FaceVehicule.AVANT,
        confiance=confiance,
    )


@pytest.mark.parametrize(
    "confiance",
    [math.nan, -0.001, 1.001, -1.0, 2.0, math.inf, -math.inf],
    ids=["nan", "sous_zero", "sur_un", "moins_un", "deux", "inf", "moins_inf"],
)
def test_confiance_invalide_leve_valueerror(confiance):
    with pytest.raises(ValueError, match="confiance"):
        _anomalie(confiance)


@pytest.mark.parametrize("confiance", [0.0, 0.5, 1.0], ids=["zero", "milieu", "un"])
def test_confiance_valide_acceptee(confiance):
    assert _anomalie(confiance).confiance == confiance

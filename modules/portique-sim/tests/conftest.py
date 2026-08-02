"""Fixtures du banc N3 : chaque scénario est rejoué UNE fois par session
(le résultat est immuable et partagé par tous les tests)."""

from __future__ import annotations

import pytest

from portique_sim import config_defaut, rejouer_passage, tous_les_scenarios


@pytest.fixture(scope="session")
def resultats():
    """{nom: (ScenarioPassage, DossierSimule)} pour S1..S7."""
    config = config_defaut()
    return {
        sc.nom: (sc, rejouer_passage(sc, config)) for sc in tous_les_scenarios()
    }

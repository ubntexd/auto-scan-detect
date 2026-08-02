"""Oracle §4.5 — séquence : trou, doublon, séquence complète."""

from __future__ import annotations

import pytest

from qc import controler_sequence

ATTENDUES = [
    "AVANT_DIFFUSE",
    "AVANT_RASANTE_G",
    "AVANT_RASANTE_D",
    "ARRIERE_DIFFUSE",
    "CONTEXTE",
]


@pytest.mark.exigence("EXG-QLT-011")
def test_sequence_avec_trou():
    recues = [v for v in ATTENDUES if v != "AVANT_RASANTE_D"]
    resultat = controler_sequence(ATTENDUES, recues)
    assert resultat.manquantes == ("AVANT_RASANTE_D",)
    assert resultat.doublons == ()
    assert resultat.inattendues == ()
    assert resultat.conforme is False


def test_sequence_avec_doublon():
    recues = ATTENDUES + ["AVANT_DIFFUSE"]
    resultat = controler_sequence(ATTENDUES, recues)
    assert resultat.manquantes == ()
    assert resultat.doublons == ("AVANT_DIFFUSE",)
    assert resultat.inattendues == ()
    assert resultat.conforme is False


def test_sequence_complete_conforme():
    resultat = controler_sequence(ATTENDUES, list(ATTENDUES))
    assert resultat.manquantes == ()
    assert resultat.doublons == ()
    assert resultat.inattendues == ()
    assert resultat.conforme is True


def test_sequence_vue_inattendue_perte_index():
    recues = ATTENDUES + ["VUE_INCONNUE"]
    resultat = controler_sequence(ATTENDUES, recues)
    assert resultat.inattendues == ("VUE_INCONNUE",)
    assert resultat.conforme is False


def test_sequence_trou_et_doublon_combines():
    recues = ["AVANT_DIFFUSE", "AVANT_DIFFUSE", "AVANT_RASANTE_G"]
    resultat = controler_sequence(ATTENDUES, recues)
    assert resultat.manquantes == (
        "AVANT_RASANTE_D",
        "ARRIERE_DIFFUSE",
        "CONTEXTE",
    )
    assert resultat.doublons == ("AVANT_DIFFUSE",)
    assert resultat.conforme is False

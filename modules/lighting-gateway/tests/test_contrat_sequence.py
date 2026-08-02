"""Contrat de séquencement : §21.1 (13 commutations confirmées dans
l'ordre), commutation ≤ 50 ms (EXG-ECL-003), déterminisme."""

from __future__ import annotations

import pytest

from lighting_gateway import (
    LATENCE_NOMINALE_MS,
    LightingController,
    Modalite,
    Orientation,
    PatternConfirmed,
    sequence_balayage,
)

# Attendu §21.1, dans l'ordre : (modalite, index_phase).
ATTENDU_21_1 = (
    # Étape 1 — diffuse, 3 acquisitions en bracketing sous un même motif.
    [(Modalite.DIFFUSE_POLARISEE, None)] * 3
    # Étapes 2–3 — rasantes gauche puis droite.
    + [(Modalite.RASANTE_GAUCHE, None), (Modalite.RASANTE_DROITE, None)]
    # Étape 4 — structurée horizontale, 4 phases.
    + [(Modalite.STRUCTUREE_H, i) for i in range(4)]
    # Étape 5 — structurée verticale, 4 phases.
    + [(Modalite.STRUCTUREE_V, i) for i in range(4)]
)


def test_sequence_balayage_est_conforme_21_1():
    seq = sequence_balayage()
    assert len(seq) == 13
    assert [(p.modalite, p.index_phase) for p in seq] == ATTENDU_21_1


@pytest.mark.exigence("EXG-ECL-004")
def test_sequence_21_1_confirmee_dans_l_ordre(ctrl):
    """Les 13 états d'éclairage du balayage sont chacun confirmés,
    dans l'ordre — une confirmation AVANT chaque acquisition."""
    confirmations = [ctrl.set_pattern(p) for p in sequence_balayage()]
    assert len(confirmations) == 13
    assert all(isinstance(c, PatternConfirmed) for c in confirmations)
    assert [
        (c.pattern.modalite, c.pattern.index_phase) for c in confirmations
    ] == ATTENDU_21_1
    # Horodatages croissants (au sens large : re-confirmations diffuses).
    horodatages = [c.t_ms for c in confirmations]
    assert horodatages == sorted(horodatages)
    # Le journal reflète le même ordre, sans faute.
    assert [entree[0] for entree in ctrl.journal] == ["confirmation"] * 13


@pytest.mark.exigence("EXG-ECL-004")
def test_diffuse_commute_une_fois_puis_reste_stable(ctrl):
    """Étape 1 : le bracketing −2/0/+2 EV ne re-commute pas l'éclairage —
    1 commutation puis 2 re-confirmations de stabilité (durée nulle)."""
    c1 = ctrl.set_pattern(sequence_balayage()[0])
    c2 = ctrl.set_pattern(sequence_balayage()[1])
    c3 = ctrl.set_pattern(sequence_balayage()[2])
    assert c1.t_ms == LATENCE_NOMINALE_MS  # commutation réelle
    assert c2.t_ms == c1.t_ms == c3.t_ms  # stabilité : durée logique nulle
    stables = [entree[3] for entree in ctrl.journal]
    assert stables == [False, True, True]


@pytest.mark.exigence("EXG-ECL-003")
def test_commutation_nominale_sous_50_ms(ctrl):
    """Chaque commutation (stabilisation comprise) dure ≤ 50 ms."""
    t_avant = ctrl.t_ms
    for pattern in sequence_balayage():
        confirmation = ctrl.set_pattern(pattern)
        assert confirmation.t_ms - t_avant <= 50
        t_avant = confirmation.t_ms


@pytest.mark.exigence("EXG-ECL-003")
def test_latence_nominale_configurable_et_bornee(fabrique_lighting):
    """La latence logique est configurable ; la nominale est ≤ 50 ms."""
    assert 0 <= LATENCE_NOMINALE_MS <= 50
    ctrl = fabrique_lighting(latence_ms=50)
    confirmation = ctrl.set_pattern(sequence_balayage()[0])
    assert confirmation.t_ms == 50
    with pytest.raises(ValueError):
        fabrique_lighting(latence_ms=-1)


def test_conforme_au_protocol(ctrl):
    assert isinstance(ctrl, LightingController)


def test_determinisme(fabrique_lighting):
    """Deux exécutions identiques produisent journaux et horodatages
    identiques (aucune horloge murale, aucun aléa)."""

    def executer():
        ctrl = fabrique_lighting()
        confirmations = []
        for i, pattern in enumerate(sequence_balayage()):
            ctrl.advance_to(ctrl.t_ms + 100 * i)
            confirmations.append(ctrl.set_pattern(pattern))
        return confirmations, ctrl.journal, ctrl.status()

    assert executer() == executer()


def test_horloge_monotone(ctrl):
    ctrl.advance_to(1_000)
    ctrl.advance_to(1_000)  # avancer « sur place » est permis
    with pytest.raises(ValueError, match="monotone"):
        ctrl.advance_to(999)

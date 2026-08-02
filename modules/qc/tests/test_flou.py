"""Oracle §4.1 — flou : monotonie de la variance du laplacien et seuils."""

from __future__ import annotations

import pytest

import synth
from qc import MetaVue, QcConfig, StatutVue, controler_vue

SIGMAS = [0.0, 0.5, 1.0, 2.0, 4.0]


def _mesure_flou(image, config=QcConfig()):
    resultat = controler_vue(image, MetaVue(nom_vue="VUE"), config)
    return resultat.controles["flou"], resultat


@pytest.mark.exigence("EXG-QLT-010")
def test_variance_laplacien_decroit_monotone_avec_le_flou():
    net = synth.damier()
    mesures = [_mesure_flou(synth.flou_gaussien(net, s))[0] for s in SIGMAS]
    for avant, apres in zip(mesures, mesures[1:]):
        assert apres < avant, f"non monotone : {mesures}"


@pytest.mark.exigence("EXG-QLT-010")
def test_statut_se_degrade_aux_seuils_configures():
    net = synth.damier()
    m_net = _mesure_flou(net)[0]
    m_moyen = _mesure_flou(synth.flou_gaussien(net, 2.0))[0]
    m_fort = _mesure_flou(synth.flou_gaussien(net, 4.0))[0]
    assert m_fort < m_moyen < m_net

    # Seuils choisis ENTRE les mesures : net → VALIDE, moyen → RÉSERVE,
    # fort → INVALIDE. Aucun seuil en dur : tout vient de QcConfig.
    config = QcConfig(
        seuil_flou_invalide=(m_fort + m_moyen) / 2,
        seuil_flou_reserve=(m_moyen + m_net) / 2,
    )
    assert _mesure_flou(net, config)[1].statut == StatutVue.VALIDE
    assert (
        _mesure_flou(synth.flou_gaussien(net, 2.0), config)[1].statut
        == StatutVue.ACCEPTABLE_AVEC_RESERVE
    )
    assert (
        _mesure_flou(synth.flou_gaussien(net, 4.0), config)[1].statut
        == StatutVue.INVALIDE
    )

    # Une seconde config déplace la frontière : le même flou moyen devient
    # INVALIDE (preuve supplémentaire qu'aucun seuil n'est en dur).
    config_stricte = QcConfig(
        seuil_flou_invalide=(m_moyen + m_net) / 2,
        seuil_flou_reserve=m_net * 2.0,
    )
    assert (
        _mesure_flou(synth.flou_gaussien(net, 2.0), config_stricte)[1].statut
        == StatutVue.INVALIDE
    )

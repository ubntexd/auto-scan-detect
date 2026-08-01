"""Scénario complet rejoué (oracle §4.4 de la MISSION) : approche → avant →
lavage → retour → après → rapport, portique redevenu READY dès la sortie du
véhicule."""

from __future__ import annotations

import pytest

from orchestrator import (
    DossierMachine,
    EtatDossier,
    EtatPortique,
    Evenement,
    Gardes,
    PortiqueMachine,
)
from orchestrator import actions as act

P = EtatPortique
D = EtatDossier
E = Evenement


def _g(**kwargs) -> Gardes:
    return Gardes(horodatage="2026-08-01T12:00:00Z", **kwargs)


@pytest.mark.exigence("EXG-CYC-004")
def test_scenario_complet_bout_en_bout():
    portique = PortiqueMachine()
    assert portique.etat is P.OFFLINE

    # Démarrage
    portique.traiter(E.MISE_SOUS_TENSION, _g())
    portique.traiter(E.SERVICES_DEMARRES, _g())
    portique.traiter(E.AUTOTEST_OK, _g())
    assert portique.etat is P.READY

    # Approche : le dossier est créé (action CreerDossier)
    transition = portique.traiter(E.DETECTION_APPROCHE, _g())
    assert act.CreerDossier() in transition.actions
    dossier = DossierMachine()
    assert dossier.etat is D.OUVERT

    # Positionnement et scan avant
    portique.traiter(E.VEHICULE_EN_ZONE, _g())
    portique.traiter(E.ARRET_DETECTE, _g())
    portique.traiter(E.POSE_CONFORME, _g())
    portique.traiter(E.STABLE, _g())
    portique.traiter(E.SEQUENCE_TERMINEE, _g())
    portique.traiter(E.QUALITE_CONFORME, _g())
    portique.traiter(E.SEQUENCE_TERMINEE, _g())
    assert portique.etat is P.SCAN_COMPLETE

    portique.traiter(E.SCAN_AVANT, _g())
    dossier.traiter(E.SCAN_AVANT, _g())
    assert portique.etat is P.BEFORE_PROCESSING
    assert dossier.etat is D.AVANT_EN_COURS

    # Autorisation de lavage (6 conditions réunies) puis sortie
    transition = portique.traiter(E.ANALYSE_TERMINEE, _g())
    assert portique.etat is P.WASH_AUTHORIZED
    assert act.NotifierRohanWash() in transition.actions

    portique.traiter(E.VEHICULE_SORTI, _g())
    dossier.traiter(E.VEHICULE_SORTI, _g())
    # Portique redevenu READY dès la sortie du véhicule
    assert portique.etat is P.READY
    assert dossier.etat is D.WAITING_AFTER

    # Retour identifié : reprise en scan après
    transition = portique.traiter(E.RETOUR_IDENTIFIE, _g(dossier_avant_trouve=True))
    assert act.ReprendreScanApres() in transition.actions
    assert portique.etat is P.POSITIONING

    portique.traiter(E.ARRET_DETECTE, _g())
    portique.traiter(E.POSE_CONFORME, _g())
    portique.traiter(E.STABLE, _g())
    portique.traiter(E.SEQUENCE_TERMINEE, _g())
    portique.traiter(E.QUALITE_CONFORME, _g())
    portique.traiter(E.AUCUNE_ZONE, _g())
    assert portique.etat is P.SCAN_COMPLETE

    # Scan après : le portique est libéré, le dossier part en analyse
    portique.traiter(E.SCAN_APRES, _g())
    dossier.traiter(E.SCAN_APRES, _g())
    assert portique.etat is P.READY
    assert dossier.etat is D.AFTER_PROCESSING

    # Analyse, comparaison, rapport
    dossier.traiter(E.ANALYSE_TERMINEE, _g())
    assert dossier.etat is D.COMPARING
    transition = dossier.traiter(E.COMPARAISON_TERMINEE, _g(score_recalage_suffisant=True))
    assert dossier.etat is D.REPORT_READY
    assert act.EmettreVerdict() in transition.actions
    assert act.GenererRapport() in transition.actions

    # Le portique est resté disponible pendant toute la fin de vie du dossier
    assert portique.etat is P.READY


@pytest.mark.exigence("EXG-CYC-002")
def test_journal_du_scenario_est_journalisable():
    """Chaque transition du journal porte l'horodatage fourni par l'appelant
    et le couple (état, événement)."""
    portique = PortiqueMachine()
    horodatages = ["t1", "t2", "t3"]
    portique.traiter(E.MISE_SOUS_TENSION, Gardes(horodatage="t1"))
    portique.traiter(E.SERVICES_DEMARRES, Gardes(horodatage="t2"))
    portique.traiter(E.AUTOTEST_OK, Gardes(horodatage="t3"))
    assert [t.horodatage for t in portique.journal] == horodatages
    assert [t.enregistrement["etat_courant"] for t in portique.journal] == [
        "OFFLINE", "STARTING", "SELF_TEST",
    ]


@pytest.mark.exigence("EXG-CYC-002")
def test_arret_urgence_puis_rearmement_oblige_autotest():
    """Arrêt d'urgence en plein scan, réarmement obligatoire vers SELF_TEST."""
    portique = PortiqueMachine(etat=P.SCANNING_SWEEP)
    portique.traiter(E.ARRET_URGENCE, _g())
    assert portique.etat is P.EMERGENCY_STOP
    transition = portique.traiter(E.REARMEMENT_MANUEL, _g(acquittement_operateur=True))
    assert portique.etat is P.SELF_TEST
    assert act.LancerAutotestComplet() in transition.actions

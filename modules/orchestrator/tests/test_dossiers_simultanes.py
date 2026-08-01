"""EXG-CYC-004 — deux automates distincts ; plusieurs dossiers simultanément
en WAITING_AFTER pendant que le portique traite un autre véhicule."""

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

P = EtatPortique
D = EtatDossier
E = Evenement


def _g(**kwargs) -> Gardes:
    return Gardes(horodatage="2026-08-01T12:00:00Z", **kwargs)


def _cycle_avant_jusqu_a_la_sortie(portique: PortiqueMachine) -> DossierMachine:
    """Fait passer un véhicule : approche → scan avant → lavage → sortie.
    Retourne son dossier, laissé en WAITING_AFTER."""
    dossier = DossierMachine()
    portique.traiter(E.DETECTION_APPROCHE, _g())
    portique.traiter(E.VEHICULE_EN_ZONE, _g())
    portique.traiter(E.ARRET_DETECTE, _g())
    portique.traiter(E.POSE_CONFORME, _g())
    portique.traiter(E.STABLE, _g())
    portique.traiter(E.SEQUENCE_TERMINEE, _g())
    portique.traiter(E.QUALITE_CONFORME, _g())
    portique.traiter(E.SEQUENCE_TERMINEE, _g())
    portique.traiter(E.SCAN_AVANT, _g())
    dossier.traiter(E.SCAN_AVANT, _g())
    portique.traiter(E.ANALYSE_TERMINEE, _g())
    portique.traiter(E.VEHICULE_SORTI, _g())
    dossier.traiter(E.VEHICULE_SORTI, _g())
    assert portique.etat is P.READY
    assert dossier.etat is D.WAITING_AFTER
    return dossier


@pytest.mark.exigence("EXG-CYC-004")
def test_trois_dossiers_simultanes_en_waiting_after():
    """3 véhicules passent leur scan avant et partent au lavage ; leurs 3
    dossiers restent simultanément en WAITING_AFTER pendant que le portique
    retraite un 4e véhicule."""
    portique = PortiqueMachine(etat=P.READY)

    dossiers = [_cycle_avant_jusqu_a_la_sortie(portique) for _ in range(3)]
    assert [d.etat for d in dossiers] == [D.WAITING_AFTER] * 3

    # Le portique retraite un 4e véhicule pendant que les 3 dossiers attendent
    portique.traiter(E.DETECTION_APPROCHE, _g())
    portique.traiter(E.VEHICULE_EN_ZONE, _g())
    portique.traiter(E.ARRET_DETECTE, _g())
    assert portique.etat is P.POSITION_CHECK
    assert [d.etat for d in dossiers] == [D.WAITING_AFTER] * 3

    # Chaque dossier vit sa propre vie : le 1er revient, le 2e expire,
    # le 3e attend toujours — sans aucun couplage avec le portique.
    dossiers[0].traiter(E.SCAN_APRES, _g())
    dossiers[1].traiter(E.DELAI_DEPASSE, _g(delai_apres_timeout_depasse=True))
    assert dossiers[0].etat is D.AFTER_PROCESSING
    assert dossiers[1].etat is D.CLOS_INCOMPLET
    assert dossiers[2].etat is D.WAITING_AFTER
    assert portique.etat is P.POSITION_CHECK


@pytest.mark.exigence("EXG-CYC-004")
def test_les_deux_automates_sont_distincts():
    """Les ensembles d'états sont disjoints et chaque automate refuse les
    états de l'autre (aucun état de dossier dans EtatPortique)."""
    etats_portique = {e.value for e in EtatPortique}
    etats_dossier = {e.value for e in EtatDossier}
    assert etats_portique.isdisjoint(etats_dossier)
    # Les états d'attente/comparaison/rapport sont bien côté dossier
    assert {"WAITING_AFTER", "AFTER_PROCESSING", "COMPARING", "REPORT_READY"} <= etats_dossier

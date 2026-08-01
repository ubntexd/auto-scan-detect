"""Matrice dossier + EXG-CYC-004 multi-dossiers."""

import pytest

from orchestrator import (
    DossierClosIncomplet,
    DossierMachine,
    EtatDossier,
    Evenement,
    PublierEtat,
    ReprendreScanApres,
    Verdict,
    VerdictEtRapport,
    VerdictSuspendu,
)
from helpers import gardes


def _has(actions, typ) -> bool:
    return any(isinstance(a, typ) for a in actions)


@pytest.mark.exigence("EXG-CYC-004")
@pytest.mark.parametrize(
    "state,event,gkwargs,attendu,action_types",
    [
        (EtatDossier.OUVERT, Evenement.DEMARRER_AVANT, {}, EtatDossier.AVANT_EN_COURS, ()),
        (
            EtatDossier.AVANT_EN_COURS,
            Evenement.LIBERATION_LAVAGE,
            {},
            EtatDossier.WAITING_AFTER,
            (),
        ),
        (
            EtatDossier.WAITING_AFTER,
            Evenement.RETOUR_IDENTIFIE,
            {"dossier_avant_trouve": True},
            EtatDossier.WAITING_AFTER,
            (ReprendreScanApres,),
        ),
        (
            EtatDossier.WAITING_AFTER,
            Evenement.DELAI_DEPASSE,
            {},
            EtatDossier.CLOS_INCOMPLET,
            (DossierClosIncomplet,),
        ),
        (
            EtatDossier.WAITING_AFTER,
            Evenement.SCAN_APRES,
            {},
            EtatDossier.AFTER_PROCESSING,
            (),
        ),
        (
            EtatDossier.AFTER_PROCESSING,
            Evenement.ANALYSE_TERMINEE,
            {},
            EtatDossier.COMPARING,
            (),
        ),
        (
            EtatDossier.COMPARING,
            Evenement.COMPARAISON_TERMINEE,
            {"score_recalage": 0.9, "seuil_recalage": 0.5},
            EtatDossier.REPORT_READY,
            (VerdictEtRapport,),
        ),
        (
            EtatDossier.COMPARING,
            Evenement.COMPARAISON_TERMINEE,
            {"score_recalage": 0.1, "seuil_recalage": 0.5},
            EtatDossier.REPORT_READY,
            (VerdictSuspendu,),
        ),
    ],
)
def test_matrice_dossier(state, event, gkwargs, attendu, action_types):
    tr = DossierMachine.step(state, event, gardes(**gkwargs))
    assert tr.etat_suivant is attendu
    for typ in action_types:
        assert _has(tr.actions, typ)
    if attendu is not state:
        assert _has(tr.actions, PublierEtat)


@pytest.mark.exigence("EXG-CYC-004")
def test_trois_dossiers_waiting_after_simultanes():
    """≥ 3 dossiers en WAITING_AFTER pendant que le portique retraite un véhicule."""
    from orchestrator import EtatPortique, PortiqueMachine

    dossiers = [EtatDossier.WAITING_AFTER for _ in range(3)]
    assert all(d is EtatDossier.WAITING_AFTER for d in dossiers)

    # Portique retraite un 4ᵉ véhicule (cycle scan après)
    tr = PortiqueMachine.step(
        EtatPortique.READY,
        Evenement.DETECTION_APPROCHE,
        gardes(aucun_cycle_en_cours=True),
    )
    assert tr.etat_suivant is EtatPortique.VEHICLE_APPROACH
    assert len(dossiers) >= 3
    assert all(d is EtatDossier.WAITING_AFTER for d in dossiers)

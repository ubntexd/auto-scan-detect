"""EXG-CYC-031 — aucun chemin ne produit un état « complet » (REPORT_READY)
avec un pipeline incomplet."""

from __future__ import annotations

import pytest

from orchestrator import (
    EtatDossier,
    EtatPortique,
    Evenement,
    Gardes,
    PAIRES_LEGALES_DOSSIER,
    step_dossier,
    step_portique,
)
from orchestrator import actions as act

P = EtatPortique
D = EtatDossier
E = Evenement
H = "2026-08-01T12:00:00Z"

# Variantes de gardes forçant toutes les branches de l'automate dossier.
_VARIANTES = [
    Gardes(horodatage=H),
    Gardes(horodatage=H, score_recalage_suffisant=False),
    Gardes(horodatage=H, dossier_complet=False),
    Gardes(horodatage=H, score_recalage_suffisant=False, dossier_complet=False),
    Gardes(horodatage=H, delai_apres_timeout_depasse=True),
]


@pytest.mark.exigence("EXG-CYC-031")
def test_report_ready_seulement_depuis_comparing():
    """La seule porte d'entrée de REPORT_READY est COMPARING (pipeline
    complet : scan avant + scan après + comparaison)."""
    origines = set()
    for (etat, evenement) in PAIRES_LEGALES_DOSSIER:
        for gardes in _VARIANTES:
            try:
                transition = step_dossier(etat, evenement, gardes)
            except Exception:
                continue
            if transition.etat_suivant is D.REPORT_READY:
                origines.add((etat, evenement))
    assert origines == {(D.COMPARING, E.COMPARAISON_TERMINEE)}


@pytest.mark.exigence("EXG-CYC-031")
def test_delai_depasse_clot_incomplet_jamais_report_ready():
    """Le timeout d'attente du retour ne produit JAMAIS un dossier
    « complet » : il clôt en CLOS_INCOMPLET avec marquage explicite."""
    transition = step_dossier(
        D.WAITING_AFTER, E.DELAI_DEPASSE, Gardes(horodatage=H)
    )
    assert transition.etat_suivant is D.CLOS_INCOMPLET
    assert transition.etat_suivant is not D.REPORT_READY
    assert act.CloreDossierIncomplet() in transition.actions
    assert act.MarquerDossierIncomplet() in transition.actions
    # et aucun verdict ni rapport n'est produit sur ce chemin
    types = {type(a) for a in transition.actions}
    assert act.EmettreVerdict not in types
    assert act.GenererRapport not in types


@pytest.mark.exigence("EXG-CYC-031")
def test_scan_complete_sur_qualite_insuffisante_est_marque_incomplet():
    """Côté portique : SCAN_COMPLETE atteint après 2 échecs qualité porte le
    marquage « dossier incomplet » — le dossier ne pourra pas être présenté
    comme complet."""
    transition = step_portique(
        P.SWEEP_PROCESSING,
        E.QUALITE_INSUFFISANTE,
        Gardes(horodatage=H, essais_qualite=2),
    )
    assert transition.etat_suivant is P.SCAN_COMPLETE
    assert act.MarquerDossierIncomplet() in transition.actions


@pytest.mark.exigence("EXG-CYC-031")
def test_verdict_affirmatif_seulement_si_dossier_complet():
    """Audit tour 2 : aucun chemin du dossier ne produit EmettreVerdict
    (affirmatif) quand `dossier_complet=False` — le trou incomplet →
    COMPARING → REPORT_READY affirmatif est fermé."""
    for (etat, evenement) in PAIRES_LEGALES_DOSSIER:
        for gardes in _VARIANTES:
            if gardes.dossier_complet:
                continue
            try:
                transition = step_dossier(etat, evenement, gardes)
            except Exception:
                continue
            types = {type(a) for a in transition.actions}
            assert act.EmettreVerdict not in types, (
                f"verdict affirmatif sur dossier incomplet : {etat} --{evenement}-->"
            )
    # et le chemin suspendu existe bien
    transition = step_dossier(
        D.COMPARING,
        E.COMPARAISON_TERMINEE,
        Gardes(horodatage=H, dossier_complet=False),
    )
    assert any(isinstance(a, act.EmettreVerdictSuspendu) for a in transition.actions)


@pytest.mark.exigence("EXG-CYC-031")
def test_clos_incomplet_est_terminal():
    """Aucun événement ne fait sortir un dossier de CLOS_INCOMPLET (en
    particulier vers REPORT_READY)."""
    for evenement in Evenement:
        assert (D.CLOS_INCOMPLET, evenement) not in PAIRES_LEGALES_DOSSIER

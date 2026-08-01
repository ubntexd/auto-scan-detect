"""Propriété inverse (EXG-CYC-001) : tout couple (état, événement) absent de
la matrice §20.2 lève TransitionInterdite, avec un enregistrement d'anomalie
logicielle retourné (jamais logué par le module). Énumération exhaustive du
produit cartésien états × événements pour les DEUX automates."""

from __future__ import annotations

import pytest

from orchestrator import (
    EtatDossier,
    EtatPortique,
    Evenement,
    Gardes,
    PAIRES_LEGALES_DOSSIER,
    PAIRES_LEGALES_PORTIQUE,
    TransitionInterdite,
    step_dossier,
    step_portique,
)

H = "2026-08-01T12:00:00Z"
GARDES_NOMINALES = Gardes(horodatage=H)


def _verifier_anomalie(exc: TransitionInterdite, automate, etat, evenement):
    anomalie = exc.anomalie
    assert anomalie.code == "TRANSITION_INTERDITE"
    assert anomalie.automate == automate
    assert anomalie.etat == etat.value
    assert anomalie.evenement == evenement.value
    assert anomalie.horodatage == H
    assert anomalie.detail


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize("etat", list(EtatPortique), ids=[e.value for e in EtatPortique])
def test_produit_cartesien_portique(etat):
    """Exhaustif : pour chaque état du portique, chaque événement hors matrice
    lève TransitionInterdite ; chaque événement dans la matrice passe."""
    for evenement in Evenement:
        if (etat, evenement) in PAIRES_LEGALES_PORTIQUE:
            transition = step_portique(etat, evenement, GARDES_NOMINALES)
            assert transition.etat_courant is etat
        else:
            with pytest.raises(TransitionInterdite) as excinfo:
                step_portique(etat, evenement, GARDES_NOMINALES)
            _verifier_anomalie(excinfo.value, "PORTIQUE", etat, evenement)


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize("etat", list(EtatDossier), ids=[e.value for e in EtatDossier])
def test_produit_cartesien_dossier(etat):
    for evenement in Evenement:
        if (etat, evenement) in PAIRES_LEGALES_DOSSIER:
            transition = step_dossier(etat, evenement, GARDES_NOMINALES)
            assert transition.etat_courant is etat
        else:
            with pytest.raises(TransitionInterdite) as excinfo:
                step_dossier(etat, evenement, GARDES_NOMINALES)
            _verifier_anomalie(excinfo.value, "DOSSIER", etat, evenement)


@pytest.mark.exigence("EXG-CYC-001")
def test_nombre_de_paires_legales():
    """Verrouille la taille de la matrice : toute ligne ajoutée ou retirée
    doit être justifiée. 29 lignes spécifiques (dont SA-1 : DEGRADED
    --vehicule_sorti--> READY) dont 4 doublées par garde
    (pose/stabilité/qualité/conditions) = 25 couples, plus arret_urgence
    × 20 états et demande_maintenance × 18 états (Q5 DÉCIDÉ : interdite
    depuis EMERGENCY_STOP et OFFLINE)."""
    assert len(PAIRES_LEGALES_PORTIQUE) == 25 + len(EtatPortique) + (len(EtatPortique) - 2)
    # 7 lignes dossier dont 1 doublée par garde (score de recalage) = 6 couples
    assert len(PAIRES_LEGALES_DOSSIER) == 6


GARDE_EN_ECHEC = [
    ("maintenance_avec_cycle_actif", "P", EtatPortique.SCANNING_SWEEP,
     Evenement.DEMANDE_MAINTENANCE, {"aucun_cycle_actif": False}),
    ("detection_avec_cycle_en_cours", "P", EtatPortique.READY,
     Evenement.DETECTION_APPROCHE, {"aucun_cycle_en_cours": False}),
    ("vehicule_en_zone_deux_vehicules", "P", EtatPortique.VEHICLE_APPROACH,
     Evenement.VEHICULE_EN_ZONE, {"un_seul_vehicule": False}),
    ("rearmement_sans_acquittement", "P", EtatPortique.EMERGENCY_STOP,
     Evenement.REARMEMENT_MANUEL, {"acquittement_operateur": False}),
    ("retour_sans_dossier_avant", "P", EtatPortique.READY,
     Evenement.RETOUR_IDENTIFIE, {"dossier_avant_trouve": False}),
    ("delai_non_depasse", "D", EtatDossier.WAITING_AFTER,
     Evenement.DELAI_DEPASSE, {"delai_apres_timeout_depasse": False}),
]


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize(
    "cas,automate,etat,evenement,kwargs",
    GARDE_EN_ECHEC,
    ids=[c[0] for c in GARDE_EN_ECHEC],
)
def test_garde_en_echec_transition_interdite(cas, automate, etat, evenement, kwargs):
    """Couple présent dans la matrice mais garde non satisfaite : hors
    matrice, donc TransitionInterdite + anomalie."""
    gardes = Gardes(horodatage=H, **kwargs)
    step = step_portique if automate == "P" else step_dossier
    nom = "PORTIQUE" if automate == "P" else "DOSSIER"
    with pytest.raises(TransitionInterdite) as excinfo:
        step(etat, evenement, gardes)
    _verifier_anomalie(excinfo.value, nom, etat, evenement)


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize(
    "etat",
    [EtatPortique.EMERGENCY_STOP, EtatPortique.OFFLINE],
    ids=["EMERGENCY_STOP", "OFFLINE"],
)
def test_maintenance_interdite_depuis_emergency_stop_et_offline(etat):
    """Q5 DÉCIDÉ (audit tour 2, EXG-SEC-004) : demande_maintenance est
    interdite depuis EMERGENCY_STOP (réarmement acquitté obligatoire d'abord)
    et depuis OFFLINE."""
    with pytest.raises(TransitionInterdite) as excinfo:
        step_portique(etat, Evenement.DEMANDE_MAINTENANCE, GARDES_NOMINALES)
    _verifier_anomalie(excinfo.value, "PORTIQUE", etat, Evenement.DEMANDE_MAINTENANCE)


@pytest.mark.exigence("EXG-CYC-001")
@pytest.mark.parametrize(
    "evenement_invalide",
    ["EVENEMENT_INVENTE", None, 42],
    ids=["chaine", "None", "entier"],
)
def test_evenement_de_type_inconnu_refuse(evenement_invalide):
    """Audit tour 2 : un événement qui n'est pas un membre d'`Evenement` est
    rejeté de façon contrôlée (TypeError), symétriquement à la validation de
    l'état — jamais d'AttributeError interne."""
    with pytest.raises(TypeError):
        step_portique(EtatPortique.READY, evenement_invalide, GARDES_NOMINALES)
    with pytest.raises(TypeError):
        step_dossier(EtatDossier.WAITING_AFTER, evenement_invalide, GARDES_NOMINALES)


@pytest.mark.exigence("EXG-CYC-001")
def test_etat_du_mauvais_automate_refuse():
    """Un état de dossier passé à l'automate portique (et inversement) est
    rejeté : les deux automates sont réellement distincts."""
    with pytest.raises(TypeError):
        step_portique(EtatDossier.WAITING_AFTER, Evenement.SCAN_APRES, GARDES_NOMINALES)
    with pytest.raises(TypeError):
        step_dossier(EtatPortique.READY, Evenement.DETECTION_APPROCHE, GARDES_NOMINALES)

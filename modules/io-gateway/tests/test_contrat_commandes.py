"""Contrat — commandes : afficheur (EXG-CAP-015/016), signal sonore
(EXG-CAP-017), barrière via automate (EXG-CAP-021)."""

from __future__ import annotations

import pytest

from conftest import consommer
from io_gateway.barriere import ActionBarriere, ReponseAutomate
from io_gateway.evenements import BarrierFault
from io_gateway.journal import CategorieJournal
from io_gateway.messages import CouleurFeu, MessageAfficheur

# ----------------------------------------------------------------------
# EXG-CAP-015 — les 7 messages du CDC
# ----------------------------------------------------------------------

TEXTES_CDC = {
    "avancer",
    "ralentir",
    "stop",
    "moteur coupé",
    "scan en cours",
    "avancer vers le lavage",
    "repositionnement demandé",
}


@pytest.mark.exigence("EXG-CAP-015")
def test_les_sept_messages_du_cdc_exactement():
    assert {m.texte for m in MessageAfficheur} == TEXTES_CDC
    assert len(MessageAfficheur) == 7


@pytest.mark.exigence("EXG-CAP-015")
def test_display_journalise_le_message(fabrique_site_io):
    io = fabrique_site_io([])
    io.advance_to(4_000)
    io.display(MessageAfficheur.STOP)
    entree = io.journal[-1]
    assert entree.categorie is CategorieJournal.COMMANDE
    assert entree.action == "display"
    assert entree.detail == "STOP"
    assert entree.t_ms == 4_000


@pytest.mark.exigence("EXG-CAP-015")
def test_display_refuse_autre_chose_qu_un_message(fabrique_site_io):
    io = fabrique_site_io([])
    with pytest.raises(TypeError):
        io.display("stop")
    with pytest.raises(TypeError):
        io.display(CouleurFeu.ROUGE)  # une couleur n'est pas un message


# ----------------------------------------------------------------------
# EXG-CAP-016 — jamais la couleur seule
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-016")
def test_chaque_message_porte_texte_et_pictogramme():
    for m in MessageAfficheur:
        assert isinstance(m.texte, str) and m.texte.strip()
        assert isinstance(m.pictogramme, str) and m.pictogramme.strip()
        # la couleur du feu n'est qu'un canal redondant
        assert isinstance(m.couleur_feu, CouleurFeu)


@pytest.mark.exigence("EXG-CAP-016")
def test_la_couleur_seule_ne_distingue_pas_les_messages():
    # Plusieurs messages partagent une même couleur : sans texte et
    # pictogramme, l'information serait perdue — ils sont donc uniques.
    textes = [m.texte for m in MessageAfficheur]
    pictos = [m.pictogramme for m in MessageAfficheur]
    couleurs = {m.couleur_feu for m in MessageAfficheur}
    assert len(set(textes)) == len(MessageAfficheur)
    assert len(set(pictos)) == len(MessageAfficheur)
    assert len(couleurs) < len(MessageAfficheur)  # la couleur ne suffit pas


# ----------------------------------------------------------------------
# EXG-CAP-017 — signal sonore bref de fin d'acquisition
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-017")
def test_beep_journalise_a_l_horloge_courante(fabrique_site_io):
    io = fabrique_site_io([])
    io.advance_to(15_000)  # fin d'acquisition
    io.beep()
    entree = io.journal[-1]
    assert entree.categorie is CategorieJournal.COMMANDE
    assert entree.action == "beep"
    assert entree.t_ms == 15_000


# ----------------------------------------------------------------------
# EXG-CAP-021 — barrière : demande via automate, réponses scriptées
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-CAP-021")
def test_barrier_request_retourne_une_reponse_automate(fabrique_site_io):
    io = fabrique_site_io([])
    reponse = io.barrier_request(ActionBarriere.OPEN)
    assert isinstance(reponse, ReponseAutomate)
    assert reponse is ReponseAutomate.ACCEPTE  # défaut nominal


@pytest.mark.exigence("EXG-CAP-021")
def test_reponses_barriere_scriptees_en_ordre(fabrique_site_io):
    io = fabrique_site_io(
        [],
        reponses_barriere=[
            ReponseAutomate.REFUSE,
            ReponseAutomate.DEFAUT,
            ReponseAutomate.ACCEPTE,
        ],
    )
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.REFUSE
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.DEFAUT
    assert io.barrier_request(ActionBarriere.CLOSE) is ReponseAutomate.ACCEPTE
    # file épuisée : retour au nominal
    assert io.barrier_request(ActionBarriere.CLOSE) is ReponseAutomate.ACCEPTE


@pytest.mark.exigence("EXG-CAP-021")
def test_barrier_fault_delivre_met_l_automate_en_defaut(fabrique_site_io):
    io = fabrique_site_io([(3_000, BarrierFault())])
    io.advance_to(3_000)
    consommer(io)
    assert io.barrier_request(ActionBarriere.OPEN) is ReponseAutomate.DEFAUT


@pytest.mark.exigence("EXG-CAP-021")
def test_barrier_request_journalise_action_et_reponse(fabrique_site_io):
    io = fabrique_site_io([])
    io.advance_to(1_000)
    io.barrier_request(ActionBarriere.CLOSE)
    entree = io.journal[-1]
    assert entree.categorie is CategorieJournal.COMMANDE
    assert entree.action == "barrier_request"
    assert entree.detail == ("CLOSE", "ACCEPTE")
    assert entree.t_ms == 1_000


@pytest.mark.exigence("EXG-CAP-021")
def test_barrier_request_refuse_action_invalide(fabrique_site_io):
    io = fabrique_site_io([])
    with pytest.raises(TypeError):
        io.barrier_request("open")


def test_reponses_barriere_invalides_refusees(fabrique_site_io):
    with pytest.raises(TypeError):
        fabrique_site_io([], reponses_barriere=["accepte"])

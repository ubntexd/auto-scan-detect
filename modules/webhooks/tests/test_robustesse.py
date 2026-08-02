"""Robustesse : file consultable, validation, horloge stricte, déterminisme."""

from __future__ import annotations

import pytest

from conftest import CIBLE, emetteur_avec
from webhooks import (
    ConfigWebhooks,
    ErreurConfig,
    ErreurEvenementInconnu,
    ErreurIdDuplique,
    ErreurRejeuEnCours,
    ErreurTypeInconnu,
    Evenement,
    Horloge,
    StatutLivraison,
    TypeEvenementWebhook,
)


def _evenement(id: str = "evt-0001") -> Evenement:
    return Evenement(
        id=id,
        type=TypeEvenementWebhook.REPORT_READY,
        dossier_id="dossier-7",
        donnees={"url": "/rapports/7"},
    )


@pytest.mark.exigence("EXG-RT-011")
def test_file_consultable_expose_echeance_exacte(horloge):
    emetteur, _ = emetteur_avec(
        horloge, echecs_initiaux=2, base_ms=250, facteur=4, max_tentatives=5
    )
    emetteur.emettre(_evenement())
    (entree,) = emetteur.file()
    assert entree.evenement_id == "evt-0001"
    assert entree.prochaine_tentative == 2
    assert entree.echeance_ms == 250
    emetteur.tick(250)
    (entree,) = emetteur.file()
    assert entree.prochaine_tentative == 3
    assert entree.echeance_ms == 250 + 250 * 4  # exponentiel : base * facteur**1


@pytest.mark.exigence("EXG-RT-010")
def test_id_duplique_et_type_hors_catalogue_refuses(horloge):
    emetteur, _ = emetteur_avec(horloge)
    emetteur.emettre(_evenement())
    with pytest.raises(ErreurIdDuplique, match="evt-0001"):
        emetteur.emettre(_evenement())
    with pytest.raises(ErreurTypeInconnu):
        emetteur.emettre(
            Evenement(id="evt-0002", type="passage.created", dossier_id="d")  # type: ignore[arg-type]
        )
    with pytest.raises(ErreurIdDuplique):
        emetteur.emettre(
            Evenement(id="", type=TypeEvenementWebhook.REPORT_READY, dossier_id="d")
        )


@pytest.mark.exigence("EXG-RT-012")
def test_rejeu_refuse_pendant_une_retentative_planifiee(horloge):
    emetteur, _ = emetteur_avec(horloge, echecs_initiaux=1)
    emetteur.emettre(_evenement())
    with pytest.raises(ErreurRejeuEnCours, match="evt-0001"):
        emetteur.rejouer("evt-0001")


@pytest.mark.exigence("EXG-RT-010")
def test_evenement_inconnu_consultation_erreur_claire(horloge):
    emetteur, _ = emetteur_avec(horloge)
    with pytest.raises(ErreurEvenementInconnu, match="evt-absent"):
        emetteur.evenement("evt-absent")


def test_config_invalide_refusee_explicitement():
    with pytest.raises(ErreurConfig, match="secret"):
        ConfigWebhooks(cible=CIBLE, secret="")
    with pytest.raises(ErreurConfig, match="cible"):
        ConfigWebhooks(cible="", secret="s")
    with pytest.raises(ErreurConfig, match="base_ms"):
        ConfigWebhooks(cible=CIBLE, secret="s", base_ms=0)
    with pytest.raises(ErreurConfig, match="facteur"):
        ConfigWebhooks(cible=CIBLE, secret="s", facteur=0)
    with pytest.raises(ErreurConfig, match="max_tentatives"):
        ConfigWebhooks(cible=CIBLE, secret="s", max_tentatives=0)


def test_horloge_logique_strictement_monotone(horloge):
    emetteur, _ = emetteur_avec(horloge)
    emetteur.tick(100)
    with pytest.raises(ValueError, match="monotone"):
        emetteur.tick(99)
    emetteur.tick(100)  # instant identique accepté (pas de recul)
    with pytest.raises(ValueError):
        Horloge(-1)


@pytest.mark.exigence("EXG-RT-011")
def test_determinisme_deux_rejeux_identiques_journaux_identiques():
    def scenario():
        horloge = Horloge()
        emetteur, transport = emetteur_avec(
            horloge, echecs_initiaux=2, base_ms=100, facteur=3, max_tentatives=4
        )
        emetteur.emettre(_evenement())
        emetteur.emettre(
            Evenement(
                id="evt-0002",
                type=TypeEvenementWebhook.DEVICE_OFFLINE,
                dossier_id="dossier-8",
            )
        )
        emetteur.tick(400)
        emetteur.rejouer("evt-0002")
        return emetteur.journal(), [a.corps for a in transport.appels]

    assert scenario() == scenario()


@pytest.mark.exigence("EXG-RT-011")
def test_plusieurs_evenements_en_file_ordre_par_echeance(horloge):
    emetteur, transport = emetteur_avec(
        horloge, echecs_initiaux=2, base_ms=100, facteur=2, max_tentatives=5
    )
    emetteur.emettre(_evenement("evt-A"))       # échec → échéance 100
    emetteur.tick(40)
    emetteur.emettre(_evenement("evt-B"))       # échec à t=40 → échéance 140
    assert [e.evenement_id for e in emetteur.file()] == ["evt-A", "evt-B"]
    emetteur.tick(140)
    assert emetteur.evenement("evt-A").statut is StatutLivraison.LIVRE
    assert emetteur.evenement("evt-B").statut is StatutLivraison.LIVRE
    # Tentatives exécutées aux instants exacts, dans l'ordre des échéances.
    assert [(t.evenement_id, t.instant_ms) for t in emetteur.journal()] == [
        ("evt-A", 0),
        ("evt-B", 40),
        ("evt-A", 100),
        ("evt-B", 140),
    ]

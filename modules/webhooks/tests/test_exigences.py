"""Oracle §3 — exigences EXG-RT-010, EXG-RT-011, EXG-RT-012."""

from __future__ import annotations

import hashlib
import hmac
import json

import pytest

from conftest import CIBLE, SECRET, emetteur_avec
from webhooks import (
    EN_TETE_SIGNATURE,
    TYPE_ALERTE_ECHEC,
    ErreurEvenementInconnu,
    Evenement,
    StatutLivraison,
    TypeEvenementWebhook,
)


def _evenement(id: str = "evt-0001") -> Evenement:
    return Evenement(
        id=id,
        type=TypeEvenementWebhook.ANALYSIS_COMPLETED,
        dossier_id="dossier-42",
        donnees={"verdict": "CONFORME"},
    )


# ---------------------------------------------------------------- EXG-RT-010


@pytest.mark.exigence("EXG-RT-010")
def test_webhook_porte_tous_les_champs_et_la_signature(horloge):
    emetteur, transport = emetteur_avec(horloge)
    ev = emetteur.emettre(_evenement())

    assert ev.statut is StatutLivraison.LIVRE
    assert len(transport.appels) == 1
    appel = transport.appels[0]
    assert appel.cible == CIBLE

    charge = json.loads(appel.corps.decode("utf-8"))
    # EXG-RT-010 : id, type, date, dossier_id, signature, tentative, statut.
    assert charge["id"] == "evt-0001"
    assert charge["type"] == "analysis.completed"
    assert charge["date"] == "2026-01-01T00:00:00.000Z"  # horloge logique t=0
    assert charge["dossier_id"] == "dossier-42"
    assert charge["numero_tentative"] == 1
    assert charge["statut"] == "EN_ATTENTE"
    assert charge["donnees"] == {"verdict": "CONFORME"}
    assert appel.en_tetes["X-Autoscan-Tentative"] == "1"


@pytest.mark.exigence("EXG-RT-010")
def test_signature_hmac_sha256_recalculee_independamment(horloge):
    """Le destinataire recalcule la signature avec hmac/hashlib, sans le module."""
    emetteur, transport = emetteur_avec(horloge)
    emetteur.emettre(_evenement())

    appel = transport.appels[0]
    attendue = "sha256=" + hmac.new(
        SECRET.encode("utf-8"), appel.corps, hashlib.sha256
    ).hexdigest()
    assert appel.en_tetes[EN_TETE_SIGNATURE] == attendue
    # Un corps altéré d'un octet invalide la signature (vérifiabilité).
    altere = appel.corps.replace(b"CONFORME", b"CONFORMX")
    falsifiee = "sha256=" + hmac.new(
        SECRET.encode("utf-8"), altere, hashlib.sha256
    ).hexdigest()
    assert falsifiee != appel.en_tetes[EN_TETE_SIGNATURE]


# ---------------------------------------------------------------- EXG-RT-011


@pytest.mark.exigence("EXG-RT-011")
def test_livraison_au_3e_essai_aux_instants_exacts_du_backoff(horloge):
    """base=100, facteur=3 : tentatives à t=0, t=100, t=100+300=400."""
    emetteur, transport = emetteur_avec(
        horloge, echecs_initiaux=2, base_ms=100, facteur=3, max_tentatives=5
    )
    ev = emetteur.emettre(_evenement())
    assert ev.statut is StatutLivraison.RETENTATIVE

    emetteur.tick(99)
    assert len(transport.appels) == 1  # avant l'échéance : rien
    emetteur.tick(100)
    assert len(transport.appels) == 2
    assert ev.statut is StatutLivraison.RETENTATIVE
    emetteur.tick(399)
    assert len(transport.appels) == 2
    emetteur.tick(400)
    assert len(transport.appels) == 3

    assert ev.statut is StatutLivraison.LIVRE
    assert ev.numero_tentative == 3
    assert [(t.numero_tentative, t.instant_ms, t.succes) for t in emetteur.journal()] == [
        (1, 0, False),
        (2, 100, False),
        (3, 400, True),
    ]
    assert emetteur.alertes() == ()
    assert emetteur.file() == ()


@pytest.mark.exigence("EXG-RT-011")
def test_tick_tardif_execute_les_retentatives_aux_instants_planifies(horloge):
    """Un tick qui saute loin ne fausse pas les instants du backoff."""
    emetteur, transport = emetteur_avec(
        horloge, echecs_initiaux=2, base_ms=100, facteur=3, max_tentatives=5
    )
    emetteur.emettre(_evenement())
    emetteur.tick(10_000)  # bien après t=100 et t=400
    assert [t.instant_ms for t in emetteur.journal()] == [0, 100, 400]
    assert emetteur.evenement("evt-0001").statut is StatutLivraison.LIVRE


@pytest.mark.exigence("EXG-RT-011")
def test_max_atteint_echec_definitif_et_alerte_webhook_failed(horloge):
    emetteur, transport = emetteur_avec(
        horloge, echecs_initiaux=99, base_ms=100, facteur=2, max_tentatives=3
    )
    ev = emetteur.emettre(_evenement())
    emetteur.tick(100)          # tentative 2
    emetteur.tick(100 + 200)    # tentative 3 → max atteint

    assert ev.statut is StatutLivraison.ECHEC_DEFINITIF
    assert ev.numero_tentative == 3
    assert len(transport.appels) == 3
    assert emetteur.file() == ()  # plus rien de planifié

    alertes = emetteur.alertes()
    assert len(alertes) == 1
    assert alertes[0].type == TYPE_ALERTE_ECHEC == "webhook.failed"
    assert alertes[0].evenement_id == "evt-0001"
    assert "3" in alertes[0].detail

    # Aucune perte silencieuse : l'événement et ses tentatives restent visibles.
    assert emetteur.evenement("evt-0001") is ev
    assert [t.succes for t in emetteur.journal()] == [False, False, False]


@pytest.mark.exigence("EXG-RT-011")
def test_exception_transport_comptee_comme_echec_jamais_perdue(horloge):
    emetteur, transport = emetteur_avec(
        horloge, exceptions_initiales=1, base_ms=50, facteur=2, max_tentatives=3
    )
    ev = emetteur.emettre(_evenement())
    assert ev.statut is StatutLivraison.RETENTATIVE
    assert "exception transport" in emetteur.journal()[0].detail
    emetteur.tick(50)
    assert ev.statut is StatutLivraison.LIVRE


# ---------------------------------------------------------------- EXG-RT-012


@pytest.mark.exigence("EXG-RT-012")
def test_rejeu_conserve_id_et_incremente_la_tentative(horloge):
    emetteur, transport = emetteur_avec(horloge)
    ev = emetteur.emettre(_evenement())
    assert ev.numero_tentative == 1

    emetteur.tick(5_000)
    rejoue = emetteur.rejouer("evt-0001")

    assert rejoue is ev                      # même événement, même id
    assert rejoue.id == "evt-0001"
    assert rejoue.numero_tentative == 2      # tentative numérotée à la suite
    assert rejoue.statut is StatutLivraison.LIVRE
    assert len(transport.appels) == 2
    charge = json.loads(transport.appels[1].corps.decode("utf-8"))
    assert charge["id"] == "evt-0001"
    assert charge["numero_tentative"] == 2
    # La signature du rejeu est elle aussi vérifiable indépendamment.
    import hashlib as _hl, hmac as _hm
    attendue = "sha256=" + _hm.new(
        SECRET.encode("utf-8"), transport.appels[1].corps, _hl.sha256
    ).hexdigest()
    assert transport.appels[1].en_tetes[EN_TETE_SIGNATURE] == attendue


@pytest.mark.exigence("EXG-RT-012")
def test_rejeu_apres_echec_definitif_ouvre_un_nouveau_cycle(horloge):
    emetteur, transport = emetteur_avec(
        horloge, echecs_initiaux=3, base_ms=100, facteur=2, max_tentatives=3
    )
    ev = emetteur.emettre(_evenement())
    emetteur.tick(100)
    emetteur.tick(300)
    assert ev.statut is StatutLivraison.ECHEC_DEFINITIF

    rejoue = emetteur.rejouer("evt-0001")
    assert rejoue.numero_tentative == 4      # numérotation continue
    assert rejoue.statut is StatutLivraison.LIVRE


@pytest.mark.exigence("EXG-RT-012")
def test_rejeu_id_inconnu_erreur_claire(horloge):
    emetteur, _ = emetteur_avec(horloge)
    with pytest.raises(ErreurEvenementInconnu, match="evt-fantome"):
        emetteur.rejouer("evt-fantome")

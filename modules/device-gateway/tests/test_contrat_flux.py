"""Contrat — flux `pull` : reprise à l'offset exact (EXG-DEV-054 /
EXG-INF-016), corruption détectée (EXG-INF-017), suppression uniquement
après confirmation d'intégrité serveur (EXG-INF-018)."""

from __future__ import annotations

import hashlib

import pytest

from conftest import assembler, ordre_balayage
from device_gateway.erreurs import (
    ImageInconnue,
    ImageSupprimee,
    IntegriteNonEtablie,
    PullInterrompu,
)


@pytest.fixture
def image_capturee(device):
    """Un shoot nominal ; retourne (device, image_id, octets_source)."""
    device.advance_to(500)
    device.arm()
    ack = device.shoot(ordre_balayage(0))
    flux = device.pull(ack.image_id)
    source = assembler(flux)  # première livraison complète de référence
    return device, ack.image_id, source


# ----------------------------------------------------------------------
# EXG-DEV-054 / EXG-INF-016 — reprise à l'offset EXACT
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-DEV-054")
def test_interruption_puis_reprise_a_l_offset_exact(device, dossier_images):
    device.arm()
    ack = device.shoot(ordre_balayage(0))
    source = sorted(dossier_images.iterdir())[0].read_bytes()
    coupure = len(source) // 2 + 7  # au milieu d'un chunk, exprès

    device.injecter_interruption_pull(ack.image_id, coupure)
    recus: list[bytes] = []
    with pytest.raises(PullInterrompu) as excinfo:
        for chunk in device.pull(ack.image_id):
            recus.append(chunk)
    premiere_partie = b"".join(recus)
    # interruption à l'offset EXACT injecté
    assert excinfo.value.offset == coupure
    assert len(premiere_partie) == coupure

    # le pull suivant reprend exactement à l'offset, sans retransmission
    flux_reprise = device.pull(ack.image_id)
    assert flux_reprise.offset == coupure
    seconde_partie = assembler(flux_reprise)
    assert premiere_partie + seconde_partie == source


@pytest.mark.exigence("EXG-DEV-054")
def test_double_interruption_puis_reprises_octets_identiques(
    device, dossier_images
):
    device.arm()
    ack = device.shoot(ordre_balayage(0))
    source = sorted(dossier_images.iterdir())[0].read_bytes()

    morceaux: list[bytes] = []
    for coupure in (41, 199):  # deux interruptions successives
        device.injecter_interruption_pull(ack.image_id, coupure)
        with pytest.raises(PullInterrompu):
            for chunk in device.pull(ack.image_id):
                morceaux.append(chunk)
    morceaux.append(assembler(device.pull(ack.image_id)))
    assert b"".join(morceaux) == source


@pytest.mark.exigence("EXG-DEV-054")
def test_injection_interruption_hors_bornes_rejetee(image_capturee):
    """R1 : une coupure à un offset ≥ taille du fichier ne se
    déclencherait jamais (injection one-shot consommée sans effet) —
    elle est rejetée explicitement au lieu d'être silencieuse."""
    device, image_id, source = image_capturee
    for hors_bornes in (len(source), len(source) + 1, -1):
        with pytest.raises(ValueError):
            device.injecter_interruption_pull(image_id, hors_bornes)
    # les bornes valides restent acceptées : 0 et taille - 1
    device.injecter_interruption_pull(image_id, len(source) - 1)
    with pytest.raises(PullInterrompu) as excinfo:
        assembler(device.pull(image_id))
    assert excinfo.value.offset == len(source) - 1
    assert assembler(device.pull(image_id)) == source[len(source) - 1 :]


@pytest.mark.exigence("EXG-INF-018")
def test_pull_rejouable_avant_confirmation(image_capturee):
    device, image_id, source = image_capturee
    # déjà livrée en entier une fois : rejouable à l'identique
    assert assembler(device.pull(image_id)) == source


@pytest.mark.exigence("EXG-DEV-054")
def test_pull_image_inconnue_erreur_claire(device):
    device.arm()
    with pytest.raises(ImageInconnue):
        device.pull("img-9999")


# ----------------------------------------------------------------------
# EXG-INF-017 — corruption : sha annoncé divergent des octets livrés
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-INF-017")
def test_corruption_detectee_par_revérification_serveur(image_capturee):
    device, image_id, _ = image_capturee
    device.injecter_corruption(image_id)
    flux = device.pull(image_id)
    octets = assembler(flux)
    # revérification côté serveur : l'empreinte annoncée ne colle pas
    assert hashlib.sha256(octets).hexdigest() != flux.sha256_terminal


@pytest.mark.exigence("EXG-INF-017")
def test_sans_corruption_le_sha_annonce_est_celui_des_octets(image_capturee):
    device, image_id, source = image_capturee
    flux = device.pull(image_id)
    octets = assembler(flux)
    assert octets == source
    assert hashlib.sha256(octets).hexdigest() == flux.sha256_terminal


# ----------------------------------------------------------------------
# EXG-INF-018 — suppression UNIQUEMENT via confirme_integrite
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-INF-018")
def test_pull_apres_confirme_integrite_erreur_claire(image_capturee):
    device, image_id, _ = image_capturee
    device.confirme_integrite(image_id)
    with pytest.raises(ImageSupprimee) as excinfo:
        device.pull(image_id)
    message = str(excinfo.value)
    assert "confirme_integrite" in message and image_id in message


@pytest.mark.exigence("EXG-INF-018")
def test_confirme_integrite_refuse_sans_livraison_complete(device):
    device.arm()
    ack = device.shoot(ordre_balayage(0))
    # jamais tirée en entier : interrompue avant la fin
    device.injecter_interruption_pull(ack.image_id, 10)
    with pytest.raises(PullInterrompu):
        assembler(device.pull(ack.image_id))
    with pytest.raises(IntegriteNonEtablie):
        device.confirme_integrite(ack.image_id)


@pytest.mark.exigence("EXG-INF-018")
def test_confirme_integrite_image_inconnue(device):
    with pytest.raises(ImageInconnue):
        device.confirme_integrite("img-0042")

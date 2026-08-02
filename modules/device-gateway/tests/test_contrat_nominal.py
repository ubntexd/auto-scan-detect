"""Contrat — séquence nominale, armement (EXG-DEV-002, EXG-DEV-044),
latence (EXG-DEV-024). Écrit contre l'interface, jamais contre une
implémentation (EXG-GEN-013)."""

from __future__ import annotations

import hashlib

import pytest

from conftest import EXPOSITION_TYPE, assembler, ordre_balayage
from device_gateway.erreurs import ArmRefused, CaptureRefused
from device_gateway.interface import CaptureDevice
from device_gateway.ordres import CaptureOrder, Modalite, ModuleOptique

# ----------------------------------------------------------------------
# Oracle §3 — séquence nominale : arm → 13 shoots → pulls complets
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-GEN-013")
def test_l_objet_sous_test_satisfait_le_protocol(device):
    assert isinstance(device, CaptureDevice)


@pytest.mark.exigence("EXG-DEV-054")
def test_sequence_nominale_13_shoots_pulls_complets_sha_verifies(
    device, dossier_images
):
    sources = sorted(dossier_images.iterdir(), key=lambda p: p.name)
    device.advance_to(1_000)
    ready = device.arm()
    assert ready.ois_actif is False

    acks = []
    for i in range(13):
        device.advance_to(1_000 + (i + 1) * 400)
        acks.append(device.shoot(ordre_balayage(i)))

    assert len({a.image_id for a in acks}) == 13  # ids uniques
    assert [a.ordre_sequence_id for a in acks] == [
        f"seq-balayage-{i:02d}" for i in range(13)
    ]
    assert all(not a.alerte_latence for a in acks)

    for ack, source in zip(acks, sources):
        flux = device.pull(ack.image_id)
        octets = assembler(flux)
        attendu = source.read_bytes()
        # octets identiques au fichier source, sha annoncé vérifié
        assert octets == attendu
        assert flux.sha256_terminal == hashlib.sha256(octets).hexdigest()


@pytest.mark.exigence("EXG-DEV-023")
def test_shoot_refuse_si_non_arme(device):
    with pytest.raises(CaptureRefused):
        device.shoot(ordre_balayage(0))


# ----------------------------------------------------------------------
# EXG-DEV-002 — OIS OFF vérifié à l'armement
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-DEV-002")
def test_ois_actif_arm_refuse(device):
    device.injecter_ois(True)
    with pytest.raises(ArmRefused) as excinfo:
        device.arm()
    assert excinfo.value.raison == "ois_actif"
    # et le refus n'arme pas : shoot reste impossible
    with pytest.raises(CaptureRefused):
        device.shoot(ordre_balayage(0))


@pytest.mark.exigence("EXG-DEV-002")
def test_ois_desactive_arm_accepte(device):
    device.injecter_ois(True)
    device.injecter_ois(False)
    ready = device.arm()
    assert ready.ois_actif is False


# ----------------------------------------------------------------------
# EXG-DEV-044 — surchauffe : retrait du cycle jusqu'à retour en plage
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-DEV-044")
def test_surchauffe_arm_refuse(device):
    device.injecter_surchauffe(47.5)
    with pytest.raises(ArmRefused) as excinfo:
        device.arm()
    assert excinfo.value.raison == "surchauffe"


@pytest.mark.exigence("EXG-DEV-044")
def test_surchauffe_en_cours_de_cycle_retire_le_terminal(device):
    device.arm()
    device.shoot(ordre_balayage(0))
    device.injecter_surchauffe(46.0)
    # retrait du cycle : le terminal n'est plus armé
    with pytest.raises(CaptureRefused):
        device.shoot(ordre_balayage(1))


@pytest.mark.exigence("EXG-DEV-044")
def test_retour_en_plage_reintegre_le_terminal(device):
    device.injecter_surchauffe(46.0)
    with pytest.raises(ArmRefused):
        device.arm()
    device.retablir_temperature(39.0)
    ready = device.arm()
    assert ready.device_id
    ack = device.shoot(ordre_balayage(0))
    assert ack.image_id


# ----------------------------------------------------------------------
# EXG-DEV-024 — latence > 500 ms → alerte sur l'ack
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-DEV-024")
def test_latence_nominale_sans_alerte(device):
    device.arm()
    device.injecter_latence(180.0)
    ack = device.shoot(ordre_balayage(0))
    assert ack.latence_ms == 180.0
    assert ack.alerte_latence is False


@pytest.mark.exigence("EXG-DEV-024")
def test_latence_superieure_a_500_ms_leve_l_alerte(device):
    device.arm()
    device.injecter_latence(620.0)
    ack = device.shoot(ordre_balayage(0))
    assert ack.latence_ms == 620.0
    assert ack.alerte_latence is True


@pytest.mark.exigence("EXG-DEV-024")
def test_latence_exactement_500_ms_sans_alerte(device):
    device.arm()
    device.injecter_latence(500.0)
    assert device.shoot(ordre_balayage(0)).alerte_latence is False


# ----------------------------------------------------------------------
# EXG-PHY-022 — exposition appliquée telle quelle, ordre validé
# ----------------------------------------------------------------------


@pytest.mark.exigence("EXG-PHY-022")
def test_ordre_exige_une_exposition_complete():
    with pytest.raises(TypeError):
        CaptureOrder(
            module=ModuleOptique.PRINCIPAL_23MM,
            modalite=Modalite.DIFFUSE_POLARISEE,
            index_phase=None,
            ordre_sequence_id="seq-x",
            exposition=None,  # type: ignore[arg-type]
        )


@pytest.mark.exigence("EXG-ECL-021")
def test_index_phase_reserve_a_la_deflectometrie():
    with pytest.raises(ValueError):
        CaptureOrder(
            module=ModuleOptique.PRINCIPAL_23MM,
            modalite=Modalite.DIFFUSE_POLARISEE,
            index_phase=2,
            ordre_sequence_id="seq-x",
            exposition=EXPOSITION_TYPE,
        )
    with pytest.raises(ValueError):
        CaptureOrder(
            module=ModuleOptique.PRINCIPAL_23MM,
            modalite=Modalite.STRUCTUREE_H,
            index_phase=None,
            ordre_sequence_id="seq-x",
            exposition=EXPOSITION_TYPE,
        )

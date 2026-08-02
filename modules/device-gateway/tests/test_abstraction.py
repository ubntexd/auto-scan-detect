"""EXG-GEN-013 — abstraction stricte : la suite de contrat ne référence
JAMAIS le fake directement (seul `conftest.py` enregistre les fabriques)
+ oracle §3 : déterminisme du journal."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import assembler, ordre_balayage

TESTS = Path(__file__).resolve().parent


@pytest.mark.exigence("EXG-GEN-013")
def test_aucun_test_de_contrat_ne_reference_le_fake():
    """Seul conftest.py (registre FABRIQUES) peut nommer le fake ; les
    tests, eux, sont rejouables tels quels contre AdbCaptureDevice."""
    interdits = re.compile(
        r"FakeCaptureDevice|device_gateway\.fake|from\s+\S*fake\s+import"
    )
    fautifs = []
    for fichier in sorted(TESTS.glob("test_*.py")):
        if fichier.name == Path(__file__).name:
            continue  # ce garde-fou porte le motif interdit dans sa regex
        if interdits.search(fichier.read_text(encoding="utf-8")):
            fautifs.append(fichier.name)
    assert fautifs == [], f"référence directe au fake dans : {fautifs}"


@pytest.mark.exigence("EXG-GEN-013")
def test_le_protocol_est_la_seule_surface_du_contrat():
    from device_gateway.interface import CaptureDevice

    membres = {
        nom
        for nom in vars(CaptureDevice)
        if not nom.startswith("_") and callable(getattr(CaptureDevice, nom))
    }
    assert membres == {"arm", "shoot", "pull", "telemetry"}


def _rejouer(fabrique, dossier):
    """Un scénario mixte complet, rejoué à l'identique."""
    device = fabrique(dossier, taille_chunk=64)
    device.advance_to(1_000)
    device.injecter_ois(True)
    try:
        device.arm()
    except Exception:
        pass
    device.injecter_ois(False)
    device.arm()
    device.advance_to(1_400)
    ack = device.shoot(ordre_balayage(0))
    device.injecter_interruption_pull(ack.image_id, 50)
    try:
        assembler(device.pull(ack.image_id))
    except Exception:
        pass
    device.advance_to(2_000)
    assembler(device.pull(ack.image_id))
    device.confirme_integrite(ack.image_id)
    device.telemetry()
    return device.journal


@pytest.mark.exigence("EXG-GEN-013")
def test_determinisme_du_journal(fabrique_device, dossier_images):
    """Deux rejeux identiques du même scénario produisent deux journaux
    strictement égaux (oracle §3)."""
    journal_1 = _rejouer(fabrique_device, dossier_images)
    journal_2 = _rejouer(fabrique_device, dossier_images)
    assert journal_1 == journal_2
    assert len(journal_1) > 0

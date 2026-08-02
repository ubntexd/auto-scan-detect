"""Fixtures de la suite de contrat `CaptureDevice`.

La suite est écrite contre l'INTERFACE (EXG-GEN-013) : chaque test
reçoit une FABRIQUE (`fabrique_device`) qui construit l'objet sous test
à partir d'un dossier d'images source. Ce conftest est le SEUL endroit
de la suite qui nomme `FakeCaptureDevice` ; en P0/TP-01 il suffira
d'ajouter `AdbCaptureDevice` (via un adaptateur offrant le même
pilotage) au registre `FABRIQUES` pour rejouer la suite telle quelle.

Pilotage requis par la suite, au-delà du contrat `CaptureDevice` :
- ``advance_to(t_ms)``            : horloge (logique pour le fake) ;
- ``journal``                     : journal consultable ;
- ``confirme_integrite(id)``      : appel serveur (EXG-INF-018) ;
- ``injecter_*`` / ``retablir_*`` : injections du contrat.
"""

from __future__ import annotations

import pytest

from device_gateway.fake import FakeCaptureDevice
from device_gateway.ordres import CaptureOrder, Exposition, Modalite, ModuleOptique

# Registre des implémentations sous test : nom -> fabrique(dossier, **kw).
FABRIQUES = {
    "fake": FakeCaptureDevice,
}

# Séquence de balayage nominale du CDC §21.1 : 13 images / terminal
# (3 diffuses en bracketing, 2 rasantes, 4+4 phases de déflectométrie).
SEQUENCE_BALAYAGE_13: list[tuple[Modalite, int | None]] = (
    [(Modalite.DIFFUSE_POLARISEE, None)] * 3
    + [(Modalite.RASANTE_GAUCHE, None), (Modalite.RASANTE_DROITE, None)]
    + [(Modalite.STRUCTUREE_H, phase) for phase in range(4)]
    + [(Modalite.STRUCTUREE_V, phase) for phase in range(4)]
)

EXPOSITION_TYPE = Exposition(
    temps_pose_s=1 / 250,
    iso=100,
    balance_blancs_k=5600,
    distance_map_m=1.8,
)


@pytest.fixture(params=sorted(FABRIQUES))
def fabrique_device(request):
    """Fabrique paramétrée : (dossier, **kwargs) -> CaptureDevice sous test."""
    return FABRIQUES[request.param]


@pytest.fixture
def dossier_images(tmp_path):
    """Dossier source de 13 fichiers image déterministes (≥ 3 chunks de
    64 octets chacun, contenus tous distincts)."""
    dossier = tmp_path / "sources"
    dossier.mkdir()
    for i in range(13):
        contenu = bytes([i]) * 100 + bytes(range(256)) * ((i % 3) + 1)
        (dossier / f"vue_{i:02d}.jpg").write_bytes(contenu)
    return dossier


@pytest.fixture
def device(fabrique_device, dossier_images):
    """Dispositif sous test sur le dossier nominal, chunks de 64 octets
    (flux multi-chunks garantis)."""
    return fabrique_device(dossier_images, taille_chunk=64)


def ordre_balayage(i: int) -> CaptureOrder:
    """Ordre n° ``i`` (0..12) de la séquence de balayage §21.1."""
    modalite, phase = SEQUENCE_BALAYAGE_13[i]
    return CaptureOrder(
        module=ModuleOptique.PRINCIPAL_23MM,
        modalite=modalite,
        index_phase=phase,
        ordre_sequence_id=f"seq-balayage-{i:02d}",
        exposition=EXPOSITION_TYPE,
    )


def assembler(flux) -> bytes:
    """Consomme un flux en entier et retourne les octets livrés."""
    return b"".join(flux)

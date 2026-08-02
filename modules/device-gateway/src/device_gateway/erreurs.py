"""Sémantique d'erreur du contrat `capture-device.md`.

Chaque erreur porte un message en clair indiquant la cause et l'action
attendue (EXG-IHM-023) — jamais un code seul.
"""

from __future__ import annotations


class ErreurCaptureDevice(Exception):
    """Base commune des erreurs du contrat CaptureDevice."""


class DeviceUnavailable(ErreurCaptureDevice):
    """Le terminal ne répond pas dans le délai d'armement (EXG-INF-015)."""


class ArmRefused(ErreurCaptureDevice):
    """`arm()` refusé : précondition non satisfaite.

    ``raison`` ∈ {"ois_actif", "surchauffe"} :
    - "ois_actif"  : OIS non désactivé (EXG-DEV-002) ;
    - "surchauffe" : température > seuil, terminal retiré du cycle
      jusqu'à retour dans la plage (EXG-DEV-044).
    """

    def __init__(self, raison: str, message: str) -> None:
        super().__init__(message)
        self.raison = raison


class CaptureRefused(ErreurCaptureDevice):
    """`shoot()` refusé (terminal non armé, ou hors cycle)."""


class PullInterrompu(ErreurCaptureDevice):
    """Flux interrompu à ``offset`` octets ; un nouveau `pull` du même
    ``image_id`` reprend EXACTEMENT à cet offset (EXG-DEV-054,
    EXG-INF-016)."""

    def __init__(self, image_id: str, offset: int) -> None:
        super().__init__(
            f"transfert de {image_id} interrompu à l'offset {offset} ; "
            f"rappeler pull({image_id!r}) pour reprendre à cet offset"
        )
        self.image_id = image_id
        self.offset = offset


class ImageInconnue(ErreurCaptureDevice):
    """`pull` ou `confirme_integrite` d'un id jamais produit par `shoot`."""


class ImageSupprimee(ErreurCaptureDevice):
    """`pull` après `confirme_integrite` : le fichier a été supprimé du
    terminal sur confirmation d'intégrité serveur (EXG-INF-018)."""


class IntegriteNonEtablie(ErreurCaptureDevice):
    """`confirme_integrite` demandé alors que le fichier n'a jamais été
    livré en entier : la suppression serait une perte (EXG-INF-018)."""

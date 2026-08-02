"""device-gateway — interface `CaptureDevice` + fake (vague 4).

Périmètre vague 4 : interface, FakeCaptureDevice, suite de contrat.
L'implémentation réelle `AdbCaptureDevice` attend TP-01 (EXG-DEV-007)
et N'EST PAS dans ce module.
"""

from .erreurs import (
    ArmRefused,
    CaptureRefused,
    DeviceUnavailable,
    ErreurCaptureDevice,
    ImageInconnue,
    ImageSupprimee,
    IntegriteNonEtablie,
    PullInterrompu,
)
from .fake import FakeCaptureDevice
from .flux import FluxImage
from .interface import CaptureDevice
from .journal import CategorieJournal, EntreeJournal
from .ordres import (
    CaptureOrder,
    Exposition,
    Modalite,
    ModuleOptique,
    Ready,
    ShootAck,
    Telemetrie,
    horodatage_utc,
)

__all__ = [
    "ArmRefused",
    "CaptureDevice",
    "CaptureOrder",
    "CaptureRefused",
    "CategorieJournal",
    "DeviceUnavailable",
    "EntreeJournal",
    "ErreurCaptureDevice",
    "Exposition",
    "FakeCaptureDevice",
    "FluxImage",
    "ImageInconnue",
    "ImageSupprimee",
    "IntegriteNonEtablie",
    "Modalite",
    "ModuleOptique",
    "PullInterrompu",
    "Ready",
    "ShootAck",
    "Telemetrie",
    "horodatage_utc",
]

"""Interface `CaptureDevice` — contrat v1.0.0
(`contracts/interfaces/capture-device.md`).

Abstraction stricte du dispositif de capture (EXG-GEN-013). Deux
implémentations obligatoires : `AdbCaptureDevice` (réelle — ATTEND
TP-01, hors périmètre vague 4) et `FakeCaptureDevice` (rejoue un
dossier d'images depuis disque). La même suite de tests de contrat
tourne contre les deux (registre `FABRIQUES` de `tests/conftest.py`).

| Méthode       | Sortie      | Sémantique d'erreur                        |
|---------------|-------------|--------------------------------------------|
| ``arm()``     | ``Ready``   | ``DeviceUnavailable`` (EXG-INF-015),       |
|               |             | ``ArmRefused`` : OIS actif (EXG-DEV-002)   |
|               |             | ou surchauffe (EXG-DEV-044)                |
| ``shoot(o)``  | ``ShootAck``| ``CaptureRefused`` si non armé ;           |
|               |             | latence > 500 ms → alerte (EXG-DEV-024)    |
| ``pull(id)``  | ``FluxImage``| reprise à l'offset exact (EXG-DEV-054) ;  |
|               |             | ``ImageSupprimee`` après confirmation      |
|               |             | d'intégrité serveur (EXG-INF-018)          |
| ``telemetry()``| ``Telemetrie`` | conforme `telemetry.schema.json`       |

Aucun paramètre automatique : l'exposition reçue est appliquée telle
quelle, verrouillée (EXG-PHY-022).
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from .flux import FluxImage
from .ordres import CaptureOrder, Ready, ShootAck, Telemetrie


@runtime_checkable
class CaptureDevice(Protocol):
    """Contrat d'accès au dispositif de capture."""

    def arm(self) -> Ready:
        """Préarme la caméra (EXG-DEV-052). Vérifie OIS OFF
        (EXG-DEV-002) et la température (EXG-DEV-044)."""
        ...

    def shoot(self, ordre: CaptureOrder) -> ShootAck:
        """Déclenche une capture selon ``ordre``, exposition appliquée
        telle quelle (EXG-PHY-022). Refuse si non armé."""
        ...

    def pull(self, image_id: str) -> FluxImage:
        """Flux du fichier par chunks + sha256 terminal. Reprend à
        l'offset exact après interruption (EXG-DEV-054). Rejouable
        tant que l'intégrité n'est pas confirmée (EXG-INF-018)."""
        ...

    def telemetry(self) -> Telemetrie:
        """Télémétrie conforme `telemetry.schema.json` (EXG-DEV-043)."""
        ...

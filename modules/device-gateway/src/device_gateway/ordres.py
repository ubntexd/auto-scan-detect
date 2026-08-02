"""Types du contrat `capture-device.md`, alignés sur
`contracts/schemas/image.schema.json`, `telemetry.schema.json` et
`enums.schema.json`.

Horloge STRICTEMENT logique : aucun ``time``/``sleep``. Les horodatages
UTC sont dérivés déterministiquement de l'horloge logique ``t_ms``
depuis une époque figée (``EPOCH_LOGIQUE``) — deux rejeux identiques
produisent des horodatages identiques.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum, unique

# Époque figée de l'horloge logique (déterminisme du journal, oracle §3).
EPOCH_LOGIQUE = datetime(2026, 1, 1, tzinfo=UTC)


def horodatage_utc(t_ms: int) -> str:
    """Horodatage ISO 8601 UTC dérivé de l'horloge logique ``t_ms``."""
    instant = EPOCH_LOGIQUE + timedelta(milliseconds=t_ms)
    return instant.isoformat(timespec="milliseconds").replace("+00:00", "Z")


@unique
class ModuleOptique(Enum):
    """`enums.schema.json#/$defs/ModuleOptique`."""

    PRINCIPAL_23MM = "PRINCIPAL_23MM"
    TELE_70MM = "TELE_70MM"
    ULTRA_GRAND_ANGLE_14MM = "ULTRA_GRAND_ANGLE_14MM"


@unique
class Modalite(Enum):
    """`enums.schema.json#/$defs/Modalite`."""

    DIFFUSE_POLARISEE = "DIFFUSE_POLARISEE"
    RASANTE_GAUCHE = "RASANTE_GAUCHE"
    RASANTE_DROITE = "RASANTE_DROITE"
    STRUCTUREE_H = "STRUCTUREE_H"
    STRUCTUREE_V = "STRUCTUREE_V"
    CONTEXTE = "CONTEXTE"


@dataclass(frozen=True, slots=True)
class Exposition:
    """Paramètres d'exposition VERROUILLÉS, appliqués tels quels
    (EXG-PHY-022) — aucun paramètre automatique. Champs alignés sur
    `image.schema.json#/properties/exposition`."""

    temps_pose_s: float
    iso: int
    balance_blancs_k: int
    distance_map_m: float

    def __post_init__(self) -> None:
        if self.temps_pose_s <= 0:
            raise ValueError("temps_pose_s doit être > 0")
        if self.iso <= 0:
            raise ValueError("iso doit être > 0")
        if self.balance_blancs_k <= 0:
            raise ValueError("balance_blancs_k doit être > 0")
        if self.distance_map_m <= 0:
            raise ValueError("distance_map_m doit être > 0 (EXG-PHY-015)")


@dataclass(frozen=True, slots=True)
class CaptureOrder:
    """Ordre de capture serveur → terminal (EXG-DEV-023).

    ``index_phase`` : déflectométrie uniquement (EXG-ECL-021), 0..3
    pour STRUCTUREE_H/STRUCTUREE_V, ``None`` sinon.
    """

    module: ModuleOptique
    modalite: Modalite
    index_phase: int | None
    ordre_sequence_id: str
    exposition: Exposition

    def __post_init__(self) -> None:
        if not isinstance(self.module, ModuleOptique):
            raise TypeError("module doit être un ModuleOptique")
        if not isinstance(self.modalite, Modalite):
            raise TypeError("modalite doit être une Modalite")
        if not self.ordre_sequence_id:
            raise ValueError("ordre_sequence_id est obligatoire (EXG-DEV-023)")
        if not isinstance(self.exposition, Exposition):
            raise TypeError("exposition doit être une Exposition")
        structuree = self.modalite in (Modalite.STRUCTUREE_H, Modalite.STRUCTUREE_V)
        if structuree:
            if self.index_phase is None or not 0 <= self.index_phase <= 3:
                raise ValueError(
                    "index_phase ∈ [0, 3] obligatoire en déflectométrie "
                    "(EXG-ECL-021)"
                )
        elif self.index_phase is not None:
            raise ValueError(
                "index_phase est réservé à la déflectométrie (EXG-ECL-021)"
            )


@dataclass(frozen=True, slots=True)
class Ready:
    """Résultat d'un `arm()` accepté : terminal préarmé (EXG-DEV-052),
    OIS OFF vérifié (EXG-DEV-002), température dans la plage."""

    device_id: str
    horodatage_utc: str
    ois_actif: bool  # toujours False sur un Ready (vérifié à l'armement)


@dataclass(frozen=True, slots=True)
class ShootAck:
    """Accusé de déclenchement.

    ``latence_ms`` : latence ordre → déclenchement ; > 500 ms lève
    ``alerte_latence`` (EXG-DEV-024). ``image_id`` : identifiant à
    passer à `pull` (le contrat n'offre aucun autre canal pour l'id).
    """

    image_id: str
    ordre_sequence_id: str
    horodatage_utc: str
    latence_ms: float
    alerte_latence: bool


@dataclass(frozen=True, slots=True)
class Telemetrie:
    """Télémétrie terminal, conforme à `telemetry.schema.json`
    (EXG-DEV-043)."""

    device_id: str
    horodatage_utc: str
    temperature_c: float
    batterie_pct: float
    en_charge: bool
    stockage_libre_mo: float
    version_app: str
    version_firmware: str

    def __post_init__(self) -> None:
        if not 0 <= self.batterie_pct <= 100:
            raise ValueError("batterie_pct doit être dans [0, 100]")

    def as_dict(self) -> dict:
        """Représentation JSON conforme au schéma (clés = schéma)."""
        return {
            "device_id": self.device_id,
            "horodatage_utc": self.horodatage_utc,
            "temperature_c": self.temperature_c,
            "batterie_pct": self.batterie_pct,
            "en_charge": self.en_charge,
            "stockage_libre_mo": self.stockage_libre_mo,
            "version_app": self.version_app,
            "version_firmware": self.version_firmware,
        }

"""Catalogue des événements webhooks — CDC §35.2, verrouillé en énumération.

Toute émission d'un type hors catalogue est refusée explicitement
(aucune perte silencieuse, EXG-RT-010).
"""

from __future__ import annotations

from enum import Enum, unique


@unique
class TypeEvenementWebhook(Enum):
    """Les 14 types de webhooks du CDC §35.2 — liste fermée."""

    PASSAGE_CREATED = "passage.created"
    VEHICLE_IDENTIFIED = "vehicle.identified"
    BEFORE_SCAN_COMPLETED = "before_scan.completed"
    WASH_AUTHORIZED = "wash.authorized"
    WASH_REJECTED = "wash.rejected"
    AFTER_SCAN_COMPLETED = "after_scan.completed"
    ANALYSIS_COMPLETED = "analysis.completed"
    PERSISTENT_DIRT_DETECTED = "persistent_dirt.detected"
    POSSIBLE_DAMAGE_DETECTED = "possible_damage.detected"
    REPORT_READY = "report.ready"
    DEVICE_OFFLINE = "device.offline"
    CALIBRATION_DRIFT = "calibration.drift"
    STORAGE_WARNING = "storage.warning"
    SYSTEM_DEGRADED = "system.degraded"


#: Type de l'alerte levée à l'échec définitif (EXG-RT-011). Ce n'est PAS un
#: événement du catalogue §35.2 : c'est une alerte interne consultable.
TYPE_ALERTE_ECHEC = "webhook.failed"


@unique
class StatutLivraison(Enum):
    """Statut de livraison porté par chaque webhook (EXG-RT-010)."""

    EN_ATTENTE = "EN_ATTENTE"          # émis, première tentative à venir ou en cours
    RETENTATIVE = "RETENTATIVE"        # échec transitoire, retentative planifiée
    LIVRE = "LIVRE"                    # accepté par le destinataire
    ECHEC_DEFINITIF = "ECHEC_DEFINITIF"  # max_tentatives atteint (EXG-RT-011)

"""io_gateway — interface `SiteIO` et fake scriptable (AUTO-SCAN DETECT).

Horloge strictement logique ; aucun temps réel dans ce paquet.
"""

from .barriere import ActionBarriere, ReponseAutomate
from .evenements import (
    PRECISION_MAX_MM,
    AmbientLight,
    BarrierFault,
    EmergencyStopActive,
    EvenementSite,
    PersonInZone,
    SecondVehicleDetected,
    VehicleApproaching,
    VehicleInZone,
    VehicleLeft,
    VehicleStopped,
    immobilite_confirmee,
)
from .fake import FakeSiteIO
from .interface import SiteIO
from .journal import CategorieJournal, EntreeJournal
from .messages import CouleurFeu, MessageAfficheur

__all__ = [
    "ActionBarriere",
    "ReponseAutomate",
    "PRECISION_MAX_MM",
    "AmbientLight",
    "BarrierFault",
    "EmergencyStopActive",
    "EvenementSite",
    "PersonInZone",
    "SecondVehicleDetected",
    "VehicleApproaching",
    "VehicleInZone",
    "VehicleLeft",
    "VehicleStopped",
    "immobilite_confirmee",
    "FakeSiteIO",
    "SiteIO",
    "CategorieJournal",
    "EntreeJournal",
    "CouleurFeu",
    "MessageAfficheur",
]

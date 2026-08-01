"""Énumérations du contrat (miroir exact de contracts/schemas/enums.schema.json).

Le module est pur (aucune E/S) : les valeurs sont transcrites ici et un test
(`tests/test_contrat_enums.py`) vérifie l'égalité stricte avec le schéma JSON
du contrat. Toute divergence est une erreur de contrat.
"""

from __future__ import annotations

from enum import Enum


class EtatPortique(str, Enum):
    """§20.1 — automate du portique (EXG-CYC-004)."""

    OFFLINE = "OFFLINE"
    STARTING = "STARTING"
    SELF_TEST = "SELF_TEST"
    READY = "READY"
    VEHICLE_APPROACH = "VEHICLE_APPROACH"
    POSITIONING = "POSITIONING"
    POSITION_CHECK = "POSITION_CHECK"
    STABILITY_CHECK = "STABILITY_CHECK"
    SCANNING_SWEEP = "SCANNING_SWEEP"
    SWEEP_PROCESSING = "SWEEP_PROCESSING"
    SCANNING_TARGET = "SCANNING_TARGET"
    SCAN_COMPLETE = "SCAN_COMPLETE"
    BEFORE_PROCESSING = "BEFORE_PROCESSING"
    WASH_AUTHORIZED = "WASH_AUTHORIZED"
    REPOSITION = "REPOSITION"
    RETRY = "RETRY"
    DEGRADED = "DEGRADED"
    MAINTENANCE = "MAINTENANCE"
    FAULT = "FAULT"
    EMERGENCY_STOP = "EMERGENCY_STOP"


class EtatDossier(str, Enum):
    """§20.1 + EXG-CYC-004 — automate du dossier, distinct du portique."""

    OUVERT = "OUVERT"
    AVANT_EN_COURS = "AVANT_EN_COURS"
    WAITING_AFTER = "WAITING_AFTER"
    AFTER_PROCESSING = "AFTER_PROCESSING"
    COMPARING = "COMPARING"
    REPORT_READY = "REPORT_READY"
    CLOS_INCOMPLET = "CLOS_INCOMPLET"


class PolitiqueDefaillance(str, Enum):
    """§22.1 INSPECTION_FAILURE_POLICY."""

    BLOCK = "BLOCK"
    DEGRADED = "DEGRADED"
    BYPASS = "BYPASS"


class Evenement(str, Enum):
    """Événements de la matrice §20.2 (vocabulaire interne au module :

    le contrat ne définit pas d'énumération d'événements ; ceci n'est donc
    pas une duplication d'un type de contrat).
    """

    MISE_SOUS_TENSION = "MISE_SOUS_TENSION"
    SERVICES_DEMARRES = "SERVICES_DEMARRES"
    AUTOTEST_OK = "AUTOTEST_OK"
    AUTOTEST_PARTIEL = "AUTOTEST_PARTIEL"
    AUTOTEST_KO = "AUTOTEST_KO"
    DETECTION_APPROCHE = "DETECTION_APPROCHE"
    VEHICULE_EN_ZONE = "VEHICULE_EN_ZONE"
    DEUX_VEHICULES = "DEUX_VEHICULES"
    ARRET_DETECTE = "ARRET_DETECTE"
    POSE_CONFORME = "POSE_CONFORME"
    POSE_NON_CONFORME = "POSE_NON_CONFORME"
    STABLE = "STABLE"
    INSTABLE = "INSTABLE"
    SEQUENCE_TERMINEE = "SEQUENCE_TERMINEE"
    QUALITE_CONFORME = "QUALITE_CONFORME"
    QUALITE_INSUFFISANTE = "QUALITE_INSUFFISANTE"
    AUCUNE_ZONE = "AUCUNE_ZONE"
    SCAN_AVANT = "SCAN_AVANT"
    SCAN_APRES = "SCAN_APRES"
    ANALYSE_TERMINEE = "ANALYSE_TERMINEE"
    VEHICULE_SORTI = "VEHICULE_SORTI"
    RETOUR_IDENTIFIE = "RETOUR_IDENTIFIE"
    DELAI_DEPASSE = "DELAI_DEPASSE"
    COMPARAISON_TERMINEE = "COMPARAISON_TERMINEE"
    ARRET_URGENCE = "ARRET_URGENCE"
    DEMANDE_MAINTENANCE = "DEMANDE_MAINTENANCE"
    REARMEMENT_MANUEL = "REARMEMENT_MANUEL"

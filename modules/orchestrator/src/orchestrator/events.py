"""Événements de la matrice §20.2."""

from enum import Enum


class Evenement(Enum):
    MISE_SOUS_TENSION = "mise_sous_tension"
    SERVICES_DEMARRES = "services_demarres"
    AUTOTEST_OK = "autotest_ok"
    AUTOTEST_PARTIEL = "autotest_partiel"
    AUTOTEST_KO = "autotest_ko"
    DETECTION_APPROCHE = "detection_approche"
    VEHICULE_EN_ZONE = "vehicule_en_zone"
    DEUX_VEHICULES = "deux_vehicules"
    ARRET_DETECTE = "arret_detecte"
    POSE_CONFORME = "pose_conforme"
    POSE_NON_CONFORME = "pose_non_conforme"
    STABLE = "stable"
    INSTABLE = "instable"
    SEQUENCE_TERMINEE = "sequence_terminee"
    QUALITE_CONFORME = "qualite_conforme"
    QUALITE_INSUFFISANTE = "qualite_insuffisante"
    AUCUNE_ZONE = "aucune_zone"
    SCAN_AVANT = "scan_avant"
    SCAN_APRES = "scan_apres"
    ANALYSE_TERMINEE = "analyse_terminee"
    VEHICULE_SORTI = "vehicule_sorti"
    RETOUR_IDENTIFIE = "retour_identifie"
    DELAI_DEPASSE = "delai_depasse"
    COMPARAISON_TERMINEE = "comparaison_terminee"
    ARRET_URGENCE = "arret_urgence"
    DEMANDE_MAINTENANCE = "demande_maintenance"
    REARMEMENT_MANUEL = "rearmement_manuel"
    # Dossier — démarrage cycle avant (appelant après CreerDossier)
    DEMARRER_AVANT = "demarrer_avant"
    # Dossier — passage WAITING_AFTER après libération lavage
    LIBERATION_LAVAGE = "liberation_lavage"

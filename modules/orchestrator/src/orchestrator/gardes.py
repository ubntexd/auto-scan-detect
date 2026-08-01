"""Gardes déjà évaluées par l'appelant — aucune horloge dans le module."""

from dataclasses import dataclass

from orchestrator.enums import PolitiqueDefaillance


@dataclass(frozen=True)
class ConditionsLavage:
    """Six conditions EXG-CYC-020 — toutes requises pour autoriser le lavage."""

    vehicule_identifie: bool
    scan_avant_exploitable: bool
    calibration_valide: bool
    aucune_anomalie_critique: bool
    score_qualite_ok: bool
    categorie_vehicule_autorisee: bool

    def toutes_reunies(self) -> bool:
        return all(
            (
                self.vehicule_identifie,
                self.scan_avant_exploitable,
                self.calibration_valide,
                self.aucune_anomalie_critique,
                self.score_qualite_ok,
                self.categorie_vehicule_autorisee,
            )
        )

    def noms_echecs(self) -> tuple[str, ...]:
        mapping = (
            ("vehicule_identifie", self.vehicule_identifie),
            ("scan_avant_exploitable", self.scan_avant_exploitable),
            ("calibration_valide", self.calibration_valide),
            ("aucune_anomalie_critique", self.aucune_anomalie_critique),
            ("score_qualite_ok", self.score_qualite_ok),
            ("categorie_vehicule_autorisee", self.categorie_vehicule_autorisee),
        )
        return tuple(nom for nom, ok in mapping if not ok)


@dataclass(frozen=True)
class Gardes:
    """Entrées d'horloge, compteurs et prédicats fournis par l'appelant."""

    horodatage: str
    sous_systemes_nominaux: bool = False
    sous_systeme_non_critique_ko: bool = False
    sous_systeme_critique_ko: bool = False
    aucun_cycle_en_cours: bool = True
    un_seul_vehicule: bool = True
    tolerances_pose_ok: bool = True
    essais_position: int = 0
    essais_stabilite: int = 0
    essais_qualite: int = 0
    stabilite_exg_phy_044: bool = True
    qualite_exg_qlt_ok: bool = True
    liste_zones_vide: bool = False
    conditions_lavage: ConditionsLavage | None = None
    politique: PolitiqueDefaillance = PolitiqueDefaillance.BLOCK
    score_recalage: float = 1.0
    seuil_recalage: float = 0.5
    dossier_avant_trouve: bool = True
    acquittement_operateur: bool = False
    pipeline_complet: bool = True

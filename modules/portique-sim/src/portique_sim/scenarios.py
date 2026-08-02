"""Bibliothèque des scénarios obligatoires S1–S7 (MISSION §2).

Un ``ScenarioPassage`` décrit un rejeu complet : les véhicules (chacun un
``SpecVehicule``), l'ordre d'entrelacement des segments ALLER/RETOUR, et
le verdict attendu (oracle §4).
"""

from __future__ import annotations

from dataclasses import dataclass, field

ALLER = "ALLER"
RETOUR = "RETOUR"


@dataclass(frozen=True)
class SpecVehicule:
    """Ce qui arrive à UN véhicule pendant son passage."""

    #: S3 — la vue obligatoire FLANC_DROIT du scan AVANT est une image 0×0.
    vue_degeneree_avant: bool = False
    #: S5 — le véhicule repart en plein scan (VehicleLeft dans la fenêtre).
    depart_en_plein_scan: bool = False
    #: S2 — bosse présente à l'APRÈS uniquement (absente à l'AVANT).
    bosse_apres: bool = False
    #: S6 — salissure localisée détectée à l'AVANT.
    salissure_avant: bool = False
    #: S6 — la même salissure encore détectée à l'APRÈS (persistante).
    salissure_apres: bool = False
    #: S4 — écart-type du bruit des points de recalage du FLANC_DROIT.
    bruit_recalage_px: float = 0.3


@dataclass(frozen=True)
class ScenarioPassage:
    """Un scénario rejouable de bout en bout, déterministe."""

    nom: str
    description: str
    vehicules: tuple[SpecVehicule, ...]
    #: Entrelacement des segments : (indice_vehicule, ALLER | RETOUR).
    ordre: tuple[tuple[int, str], ...]
    #: Verdict attendu du dossier principal (valeur de l'enum Verdict).
    verdict_attendu: str
    #: Appliquer DELAI_DEPASSE aux dossiers restés WAITING_AFTER en fin
    #: de rejeu (S3 : clôture incomplète, EXG-CYC-031).
    clore_par_timeout: bool = False
    #: Verdicts attendus par dossier (S7) ; vide = seul le principal compte.
    verdicts_attendus: tuple[str, ...] = field(default=())


def scenario_s1() -> ScenarioPassage:
    """S1 — passage nominal propre → CONFORME."""
    return ScenarioPassage(
        nom="S1",
        description="nominal propre",
        vehicules=(SpecVehicule(),),
        ordre=((0, ALLER), (0, RETOUR)),
        verdict_attendu="CONFORME",
    )


def scenario_s2() -> ScenarioPassage:
    """S2 — bosse apparue à l'APRÈS → DIFFERENCE_APRES_LAVAGE + revue."""
    return ScenarioPassage(
        nom="S2",
        description="bosse apparue apres lavage",
        vehicules=(SpecVehicule(bosse_apres=True),),
        ordre=((0, ALLER), (0, RETOUR)),
        verdict_attendu="DIFFERENCE_APRES_LAVAGE",
    )


def scenario_s3() -> ScenarioPassage:
    """S3 — vue obligatoire dégénérée (0×0) au scan AVANT →
    DOSSIER_INCOMPLET, jamais certifié (EXG-QLT-011)."""
    return ScenarioPassage(
        nom="S3",
        description="vue obligatoire degeneree au scan avant",
        vehicules=(SpecVehicule(vue_degeneree_avant=True),),
        ordre=((0, ALLER),),
        verdict_attendu="DOSSIER_INCOMPLET",
        clore_par_timeout=True,
    )


def scenario_s4() -> ScenarioPassage:
    """S4 — recalage dégradé (bruit au-delà du seuil) → A_VERIFIER,
    face NON_COMPARABLE (EXG-GEN-011)."""
    return ScenarioPassage(
        nom="S4",
        description="recalage degrade, points bruites",
        vehicules=(SpecVehicule(bruit_recalage_px=30.0),),
        ordre=((0, ALLER), (0, RETOUR)),
        verdict_attendu="A_VERIFIER",
    )


def scenario_s5() -> ScenarioPassage:
    """S5 — véhicule repart en plein scan → TransitionInterdite gérée,
    dossier non complet → ANALYSE_IMPOSSIBLE."""
    return ScenarioPassage(
        nom="S5",
        description="vehicule repart en plein scan",
        vehicules=(SpecVehicule(depart_en_plein_scan=True),),
        ordre=((0, ALLER),),
        verdict_attendu="ANALYSE_IMPOSSIBLE",
    )


def scenario_s6() -> ScenarioPassage:
    """S6 — salissure persistante confirmée → NOUVEAU_LAVAGE_RECOMMANDE."""
    return ScenarioPassage(
        nom="S6",
        description="salissure persistante avant et apres",
        vehicules=(SpecVehicule(salissure_avant=True, salissure_apres=True),),
        ordre=((0, ALLER), (0, RETOUR)),
        verdict_attendu="NOUVEAU_LAVAGE_RECOMMANDE",
    )


def scenario_s7() -> ScenarioPassage:
    """S7 — deux dossiers entrelacés (EXG-CYC-004) : le portique redevient
    READY pendant que le dossier A vit en WAITING_AFTER."""
    return ScenarioPassage(
        nom="S7",
        description="deux dossiers entrelaces, portique libere entre les deux",
        vehicules=(SpecVehicule(), SpecVehicule()),
        ordre=((0, ALLER), (1, ALLER), (1, RETOUR), (0, RETOUR)),
        verdict_attendu="CONFORME",
        verdicts_attendus=("CONFORME", "CONFORME"),
    )


def tous_les_scenarios() -> tuple[ScenarioPassage, ...]:
    return (
        scenario_s1(),
        scenario_s2(),
        scenario_s3(),
        scenario_s4(),
        scenario_s5(),
        scenario_s6(),
        scenario_s7(),
    )

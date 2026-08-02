"""portique-sim — banc d'intégration N3 (composition root, vague 3).

SEUL module autorisé à importer les API publiques des sept modules
acceptés (orchestrator, io_gateway, qc, deflectometry, detect_fuse,
registration, verdict). Rejoue un passage complet simulé de bout en bout,
en pur logiciel et horloge logique :

    rejouer_passage(scenario, config) -> DossierSimule
"""

from .config import HAUTEUR_PX, LARGEUR_PX, VUES_OBLIGATOIRES, SimConfig, config_defaut
from .scenarios import (
    ALLER,
    RETOUR,
    ScenarioPassage,
    SpecVehicule,
    scenario_s1,
    scenario_s2,
    scenario_s3,
    scenario_s4,
    scenario_s5,
    scenario_s6,
    scenario_s7,
    tous_les_scenarios,
)
from .simulateur import (
    DossierSimule,
    EntreeJournalSim,
    TraceDossier,
    rejouer_passage,
)

__all__ = [
    "ALLER",
    "RETOUR",
    "HAUTEUR_PX",
    "LARGEUR_PX",
    "VUES_OBLIGATOIRES",
    "DossierSimule",
    "EntreeJournalSim",
    "ScenarioPassage",
    "SimConfig",
    "SpecVehicule",
    "TraceDossier",
    "config_defaut",
    "rejouer_passage",
    "scenario_s1",
    "scenario_s2",
    "scenario_s3",
    "scenario_s4",
    "scenario_s5",
    "scenario_s6",
    "scenario_s7",
    "tous_les_scenarios",
]

__version__ = "1.0.0"

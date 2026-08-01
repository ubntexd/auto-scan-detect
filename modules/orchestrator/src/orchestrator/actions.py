"""Actions retournées par la fonction de transition.

Les actions ne sont JAMAIS exécutées par ce module (EXG-CYC-003 : la
publication d'état est modélisée par `PublierEtat`, pas par une E/S). Elles
sont des enregistrements immuables destinés à l'appelant.
"""

from __future__ import annotations

from dataclasses import dataclass

from .enums import PolitiqueDefaillance


@dataclass(frozen=True)
class Action:
    """Base de toutes les actions (immuable, purement descriptive)."""


# --- démarrage / autotest -------------------------------------------------
@dataclass(frozen=True)
class DemarrerServices(Action):
    pass


@dataclass(frozen=True)
class LancerAutotest(Action):
    pass


@dataclass(frozen=True)
class Alerte(Action):
    niveau: str  # "NON_CRITIQUE" | "CRITIQUE"


@dataclass(frozen=True)
class DeclarerCapaciteReduite(Action):
    """Capacité réduite déclarée (autotest partiel)."""


@dataclass(frozen=True)
class DeclarerModeDegrade(Action):
    """EXG-CYC-030 — déclaration explicite de tout passage en mode dégradé."""


# --- cycle véhicule -------------------------------------------------------
@dataclass(frozen=True)
class CreerDossier(Action):
    pass


@dataclass(frozen=True)
class GuidageConducteur(Action):
    pass


@dataclass(frozen=True)
class MessageSeparation(Action):
    pass


@dataclass(frozen=True)
class MesurerPose(Action):
    pass


@dataclass(frozen=True)
class ConsigneConducteur(Action):
    consigne: str


@dataclass(frozen=True)
class MarquerPositionnementNonConforme(Action):
    """EXG-PHY-043 — poursuite après 2 échecs, dossier marqué."""


@dataclass(frozen=True)
class ArmerTerminaux(Action):
    pass


@dataclass(frozen=True)
class DeclarerIncident(Action):
    motif: str


@dataclass(frozen=True)
class TransfererFond(Action):
    pass


@dataclass(frozen=True)
class EtablirListeZones(Action):
    pass


@dataclass(frozen=True)
class ReprendreSequence(Action):
    pass


@dataclass(frozen=True)
class MarquerDossierIncomplet(Action):
    """EXG-CYC-031 — le dossier ne sera jamais présenté comme complet."""


@dataclass(frozen=True)
class LancerAnalyseIA(Action):
    pass


# --- autorisation de lavage (EXG-CYC-020/021) -----------------------------
@dataclass(frozen=True)
class NotifierRohanWash(Action):
    pass


@dataclass(frozen=True)
class AppliquerPolitique(Action):
    politique: PolitiqueDefaillance


@dataclass(frozen=True)
class RefuserLavage(Action):
    """POLICY = BLOCK."""


@dataclass(frozen=True)
class AutoriserLavageInspectionPartielle(Action):
    """POLICY = DEGRADED — jamais de rapport certifié."""


@dataclass(frozen=True)
class MarquerInspectionPartielle(Action):
    """POLICY = DEGRADED — dossier marqué « inspection partielle »."""


@dataclass(frozen=True)
class AutoriserLavageSansInspection(Action):
    """POLICY = BYPASS."""


@dataclass(frozen=True)
class JournaliserBypass(Action):
    """POLICY = BYPASS — l'événement est journalisé (par l'appelant)."""


# --- sortie / retour / dossier -------------------------------------------
@dataclass(frozen=True)
class LibererPortique(Action):
    pass


@dataclass(frozen=True)
class ReprendreScanApres(Action):
    pass


@dataclass(frozen=True)
class CloreDossierIncomplet(Action):
    pass


@dataclass(frozen=True)
class Recaler(Action):
    pass


@dataclass(frozen=True)
class EmettreVerdict(Action):
    """Verdict affirmatif : uniquement si le pipeline est complet."""


@dataclass(frozen=True)
class EmettreVerdictSuspendu(Action):
    """EXG-GEN-011 / EXG-CYC-031 — données insuffisantes ou dossier
    incomplet : verdict suspendu, jamais affirmatif.

    `motif` : SCORE_RECALAGE_INSUFFISANT | DOSSIER_INCOMPLET.
    """

    motif: str
    mention: str = "A_VERIFIER"


@dataclass(frozen=True)
class GenererRapport(Action):
    pass


# --- sécurité / maintenance ----------------------------------------------
@dataclass(frozen=True)
class CouperMateriel(Action):
    """Coupure matérielle (arrêt d'urgence)."""


@dataclass(frozen=True)
class LancerAutotestComplet(Action):
    """Réarmement : autotest complet obligatoire."""


# --- publication d'état (EXG-CYC-003) ------------------------------------
@dataclass(frozen=True)
class PublierEtat(Action):
    """Publication temps réel de l'état sur `system.health` — modélisée,
    jamais exécutée ici."""

    etat: str

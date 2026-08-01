"""Actions à exécuter par l'appelant — jamais d'E/S dans ce module."""

from dataclasses import dataclass

from orchestrator.enums import EtatDossier, EtatPortique, PolitiqueDefaillance, Verdict


@dataclass(frozen=True)
class Action:
    """Marqueur de base des actions retournées."""


@dataclass(frozen=True)
class PublierEtat(Action):
    """EXG-CYC-003 — publication d'état modélisée, pas une E/S."""

    etat: EtatPortique | EtatDossier


@dataclass(frozen=True)
class DemarrerServices(Action):
    pass


@dataclass(frozen=True)
class LancerAutotest(Action):
    pass


@dataclass(frozen=True)
class AutotestComplet(Action):
    pass


@dataclass(frozen=True)
class Alerte(Action):
    niveau: str
    detail: str


@dataclass(frozen=True)
class DeclarerCapacite(Action):
    capacite: str


@dataclass(frozen=True)
class DeclarerModeDegrade(Action):
    """EXG-CYC-030 — déclaration explicite du mode dégradé."""

    detail: str


@dataclass(frozen=True)
class CreerDossier(Action):
    pass


@dataclass(frozen=True)
class Guidage(Action):
    pass


@dataclass(frozen=True)
class MessageSeparation(Action):
    pass


@dataclass(frozen=True)
class MesurePose(Action):
    pass


@dataclass(frozen=True)
class ConsigneConducteur(Action):
    pass


@dataclass(frozen=True)
class MarquagePositionnementNonConforme(Action):
    """EXG-PHY-043."""

    pass


@dataclass(frozen=True)
class ArmementTerminaux(Action):
    pass


@dataclass(frozen=True)
class ConsigneMoteurCoupe(Action):
    pass


@dataclass(frozen=True)
class Incident(Action):
    detail: str


@dataclass(frozen=True)
class TransfertFond(Action):
    pass


@dataclass(frozen=True)
class ListeZones(Action):
    pass


@dataclass(frozen=True)
class Reprise(Action):
    pass


@dataclass(frozen=True)
class DossierIncomplet(Action):
    motif: str


@dataclass(frozen=True)
class NotifierRohanWash(Action):
    pass


@dataclass(frozen=True)
class AppliquerPolitique(Action):
    politique: PolitiqueDefaillance
    detail: str


@dataclass(frozen=True)
class Liberation(Action):
    pass


@dataclass(frozen=True)
class PasserDossierWaitingAfter(Action):
    pass


@dataclass(frozen=True)
class DemarrerAfterProcessing(Action):
    pass


@dataclass(frozen=True)
class ReprendreScanApres(Action):
    pass


@dataclass(frozen=True)
class DossierClosIncomplet(Action):
    motif: str


@dataclass(frozen=True)
class Recalage(Action):
    pass


@dataclass(frozen=True)
class VerdictEtRapport(Action):
    verdict: Verdict
    detail: str = ""


@dataclass(frozen=True)
class VerdictSuspendu(Action):
    """EXG-GEN-011 — jamais affirmatif si données insuffisantes."""

    motif: str


@dataclass(frozen=True)
class CoupureMaterielle(Action):
    pass

"""Machine à états du portique — pure, matrice §20.2."""

from __future__ import annotations

from collections.abc import Callable
from typing import NoReturn

from orchestrator.actions import (
    Action,
    Alerte,
    AppliquerPolitique,
    ArmementTerminaux,
    AutotestComplet,
    ConsigneConducteur,
    ConsigneMoteurCoupe,
    CoupureMaterielle,
    CreerDossier,
    DeclarerCapacite,
    DeclarerModeDegrade,
    DemarrerAfterProcessing,
    DemarrerServices,
    DossierIncomplet,
    Guidage,
    Incident,
    LancerAutotest,
    Liberation,
    ListeZones,
    MarquagePositionnementNonConforme,
    MesurePose,
    MessageSeparation,
    NotifierRohanWash,
    PasserDossierWaitingAfter,
    PublierEtat,
    Reprise,
    TransfertFond,
)
from orchestrator.enums import EtatPortique, PolitiqueDefaillance
from orchestrator.events import Evenement
from orchestrator.exceptions import TransitionInterdite
from orchestrator.gardes import Gardes
from orchestrator.models import AnomalieLogicielle, EnregistrementJournal, Transition

GuardFn = Callable[[Gardes], bool]
NextFn = Callable[[Gardes], EtatPortique]
ActionFn = Callable[[Gardes], tuple[Action, ...]]
Handler = tuple[GuardFn, NextFn, ActionFn]


def _ok(_: Gardes) -> bool:
    return True


def _interdit(state: EtatPortique, event: Evenement) -> NoReturn:
    raise TransitionInterdite(
        AnomalieLogicielle(
            code="EXG-CYC-001",
            etat=state.value,
            evenement=event.value,
            message=f"Transition interdite: {state.value} + {event.value}",
        )
    )


def _fix(etat: EtatPortique) -> NextFn:
    return lambda _: etat


def _acts(*actions: Action) -> ActionFn:
    return lambda _: actions


def _finalize(
    state: EtatPortique,
    event: Evenement,
    gardes: Gardes,
    etat_suivant: EtatPortique,
    actions: tuple[Action, ...],
) -> Transition:
    return Transition(
        etat_suivant=etat_suivant,
        actions=actions,
        journal=EnregistrementJournal(
            etat=state, evenement=event, horodatage=gardes.horodatage
        ),
    )


def _pose_retry(g: Gardes) -> bool:
    return g.essais_position < 2


def _pose_force(g: Gardes) -> bool:
    return g.essais_position >= 2


def _instable_retry(g: Gardes) -> bool:
    return g.essais_stabilite < 3


def _instable_fail(g: Gardes) -> bool:
    return g.essais_stabilite >= 3


def _qualite_retry(g: Gardes) -> bool:
    return g.essais_qualite < 2


def _qualite_fail(g: Gardes) -> bool:
    return g.essais_qualite >= 2


def _lavage_ok(g: Gardes) -> bool:
    return g.conditions_lavage is not None and g.conditions_lavage.toutes_reunies()


def _lavage_ko(g: Gardes) -> bool:
    return g.conditions_lavage is not None and not g.conditions_lavage.toutes_reunies()


def _actions_partiel(_: Gardes) -> tuple[Action, ...]:
    return (
        PublierEtat(EtatPortique.DEGRADED),
        Alerte(niveau="warning", detail="sous_systeme_non_critique_ko"),
        DeclarerCapacite(capacite="partielle"),
        DeclarerModeDegrade(detail="autotest_partiel"),
    )


def _actions_pose_force(_: Gardes) -> tuple[Action, ...]:
    return (
        PublierEtat(EtatPortique.SCANNING_SWEEP),
        MarquagePositionnementNonConforme(),
    )


def _actions_qualite_fail(_: Gardes) -> tuple[Action, ...]:
    return (
        PublierEtat(EtatPortique.SCAN_COMPLETE),
        DossierIncomplet(motif="qualite_insuffisante"),
    )


def _actions_lavage_ok(_: Gardes) -> tuple[Action, ...]:
    return (PublierEtat(EtatPortique.WASH_AUTHORIZED), NotifierRohanWash())


def _actions_lavage_ko(g: Gardes) -> tuple[Action, ...]:
    echecs = g.conditions_lavage.noms_echecs() if g.conditions_lavage else ()
    detail = ",".join(echecs) if echecs else "conditions_non_reunies"
    acts: list[Action] = [
        PublierEtat(EtatPortique.DEGRADED),
        DeclarerModeDegrade(detail=detail),
        AppliquerPolitique(politique=g.politique, detail=detail),
    ]
    if g.politique is PolitiqueDefaillance.BYPASS:
        acts.append(NotifierRohanWash())
    return tuple(acts)


def _actions_sortie(_: Gardes) -> tuple[Action, ...]:
    return (
        PublierEtat(EtatPortique.READY),
        Liberation(),
        PasserDossierWaitingAfter(),
    )


# Handlers : liste ordonnée de gardes pour chaque (état, événement)
_TABLE: dict[tuple[EtatPortique, Evenement], list[Handler]] = {
    (EtatPortique.OFFLINE, Evenement.MISE_SOUS_TENSION): [
        (_ok, _fix(EtatPortique.STARTING), _acts(PublierEtat(EtatPortique.STARTING), DemarrerServices())),
    ],
    (EtatPortique.STARTING, Evenement.SERVICES_DEMARRES): [
        (_ok, _fix(EtatPortique.SELF_TEST), _acts(PublierEtat(EtatPortique.SELF_TEST), LancerAutotest())),
    ],
    (EtatPortique.SELF_TEST, Evenement.AUTOTEST_OK): [
        (lambda g: g.sous_systemes_nominaux, _fix(EtatPortique.READY), _acts(PublierEtat(EtatPortique.READY))),
    ],
    (EtatPortique.SELF_TEST, Evenement.AUTOTEST_PARTIEL): [
        (
            lambda g: g.sous_systeme_non_critique_ko and not g.sous_systeme_critique_ko,
            _fix(EtatPortique.DEGRADED),
            _actions_partiel,
        ),
    ],
    (EtatPortique.SELF_TEST, Evenement.AUTOTEST_KO): [
        (
            lambda g: g.sous_systeme_critique_ko,
            _fix(EtatPortique.FAULT),
            _acts(
                PublierEtat(EtatPortique.FAULT),
                Alerte(niveau="critique", detail="sous_systeme_critique_ko"),
            ),
        ),
    ],
    (EtatPortique.READY, Evenement.DETECTION_APPROCHE): [
        (
            lambda g: g.aucun_cycle_en_cours,
            _fix(EtatPortique.VEHICLE_APPROACH),
            _acts(PublierEtat(EtatPortique.VEHICLE_APPROACH), CreerDossier()),
        ),
    ],
    (EtatPortique.VEHICLE_APPROACH, Evenement.VEHICULE_EN_ZONE): [
        (
            lambda g: g.un_seul_vehicule,
            _fix(EtatPortique.POSITIONING),
            _acts(PublierEtat(EtatPortique.POSITIONING), Guidage()),
        ),
    ],
    (EtatPortique.VEHICLE_APPROACH, Evenement.DEUX_VEHICULES): [
        (_ok, _fix(EtatPortique.REPOSITION), _acts(PublierEtat(EtatPortique.REPOSITION), MessageSeparation())),
    ],
    (EtatPortique.POSITIONING, Evenement.ARRET_DETECTE): [
        (_ok, _fix(EtatPortique.POSITION_CHECK), _acts(PublierEtat(EtatPortique.POSITION_CHECK), MesurePose())),
    ],
    (EtatPortique.POSITION_CHECK, Evenement.POSE_CONFORME): [
        (
            lambda g: g.tolerances_pose_ok,
            _fix(EtatPortique.STABILITY_CHECK),
            _acts(PublierEtat(EtatPortique.STABILITY_CHECK)),
        ),
    ],
    (EtatPortique.POSITION_CHECK, Evenement.POSE_NON_CONFORME): [
        (
            _pose_retry,
            _fix(EtatPortique.REPOSITION),
            _acts(PublierEtat(EtatPortique.REPOSITION), ConsigneConducteur()),
        ),
        (_pose_force, _fix(EtatPortique.SCANNING_SWEEP), _actions_pose_force),
    ],
    (EtatPortique.STABILITY_CHECK, Evenement.STABLE): [
        (
            lambda g: g.stabilite_exg_phy_044,
            _fix(EtatPortique.SCANNING_SWEEP),
            _acts(PublierEtat(EtatPortique.SCANNING_SWEEP), ArmementTerminaux()),
        ),
    ],
    (EtatPortique.STABILITY_CHECK, Evenement.INSTABLE): [
        (_instable_retry, _fix(EtatPortique.STABILITY_CHECK), _acts(ConsigneMoteurCoupe())),
        (
            _instable_fail,
            _fix(EtatPortique.RETRY),
            _acts(PublierEtat(EtatPortique.RETRY), Incident(detail="stabilite")),
        ),
    ],
    (EtatPortique.SCANNING_SWEEP, Evenement.SEQUENCE_TERMINEE): [
        (
            _ok,
            _fix(EtatPortique.SWEEP_PROCESSING),
            _acts(PublierEtat(EtatPortique.SWEEP_PROCESSING), TransfertFond()),
        ),
    ],
    (EtatPortique.SWEEP_PROCESSING, Evenement.QUALITE_CONFORME): [
        (
            lambda g: g.qualite_exg_qlt_ok,
            _fix(EtatPortique.SCANNING_TARGET),
            _acts(PublierEtat(EtatPortique.SCANNING_TARGET), ListeZones()),
        ),
    ],
    (EtatPortique.SWEEP_PROCESSING, Evenement.QUALITE_INSUFFISANTE): [
        (
            _qualite_retry,
            _fix(EtatPortique.RETRY),
            _acts(PublierEtat(EtatPortique.RETRY), Reprise()),
        ),
        (_qualite_fail, _fix(EtatPortique.SCAN_COMPLETE), _actions_qualite_fail),
    ],
    (EtatPortique.SCANNING_TARGET, Evenement.SEQUENCE_TERMINEE): [
        (_ok, _fix(EtatPortique.SCAN_COMPLETE), _acts(PublierEtat(EtatPortique.SCAN_COMPLETE))),
    ],
    (EtatPortique.SCANNING_TARGET, Evenement.AUCUNE_ZONE): [
        (
            lambda g: g.liste_zones_vide,
            _fix(EtatPortique.SCAN_COMPLETE),
            _acts(PublierEtat(EtatPortique.SCAN_COMPLETE)),
        ),
    ],
    (EtatPortique.SCAN_COMPLETE, Evenement.SCAN_AVANT): [
        (
            _ok,
            _fix(EtatPortique.BEFORE_PROCESSING),
            _acts(PublierEtat(EtatPortique.BEFORE_PROCESSING)),
        ),
    ],
    (EtatPortique.SCAN_COMPLETE, Evenement.SCAN_APRES): [
        (_ok, _fix(EtatPortique.SCAN_COMPLETE), _acts(DemarrerAfterProcessing())),
    ],
    (EtatPortique.BEFORE_PROCESSING, Evenement.ANALYSE_TERMINEE): [
        (_lavage_ok, _fix(EtatPortique.WASH_AUTHORIZED), _actions_lavage_ok),
        (_lavage_ko, _fix(EtatPortique.DEGRADED), _actions_lavage_ko),
    ],
    (EtatPortique.WASH_AUTHORIZED, Evenement.VEHICULE_SORTI): [
        (_ok, _fix(EtatPortique.READY), _actions_sortie),
    ],
    (EtatPortique.EMERGENCY_STOP, Evenement.REARMEMENT_MANUEL): [
        (
            lambda g: g.acquittement_operateur,
            _fix(EtatPortique.SELF_TEST),
            _acts(PublierEtat(EtatPortique.SELF_TEST), AutotestComplet()),
        ),
    ],
}


class PortiqueMachine:
    """Automate portique (EXG-CYC-004) — distinct de DossierMachine."""

    @staticmethod
    def step(state: EtatPortique, event: Evenement, gardes: Gardes) -> Transition:
        if event is Evenement.ARRET_URGENCE:
            return _finalize(
                state,
                event,
                gardes,
                EtatPortique.EMERGENCY_STOP,
                (PublierEtat(EtatPortique.EMERGENCY_STOP), CoupureMaterielle()),
            )

        if event is Evenement.DEMANDE_MAINTENANCE:
            if not gardes.aucun_cycle_en_cours:
                _interdit(state, event)
            return _finalize(
                state,
                event,
                gardes,
                EtatPortique.MAINTENANCE,
                (PublierEtat(EtatPortique.MAINTENANCE),),
            )

        handlers = _TABLE.get((state, event))
        if not handlers:
            _interdit(state, event)

        for garde_fn, next_fn, actions_fn in handlers:
            if garde_fn(gardes):
                return _finalize(state, event, gardes, next_fn(gardes), actions_fn(gardes))

        _interdit(state, event)

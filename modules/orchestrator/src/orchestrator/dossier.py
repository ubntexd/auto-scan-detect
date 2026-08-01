"""Machine à états du dossier — pure, distincte du portique (EXG-CYC-004)."""

from __future__ import annotations

from collections.abc import Callable
from typing import NoReturn

from orchestrator.actions import (
    Action,
    DossierClosIncomplet,
    PublierEtat,
    Recalage,
    ReprendreScanApres,
    VerdictEtRapport,
    VerdictSuspendu,
)
from orchestrator.enums import EtatDossier, Verdict
from orchestrator.events import Evenement
from orchestrator.exceptions import TransitionInterdite
from orchestrator.gardes import Gardes
from orchestrator.models import AnomalieLogicielle, EnregistrementJournal, Transition

GuardFn = Callable[[Gardes], bool]
NextFn = Callable[[Gardes], EtatDossier]
ActionFn = Callable[[Gardes], tuple[Action, ...]]
Handler = tuple[GuardFn, NextFn, ActionFn]


def _ok(_: Gardes) -> bool:
    return True


def _interdit(state: EtatDossier, event: Evenement) -> NoReturn:
    raise TransitionInterdite(
        AnomalieLogicielle(
            code="EXG-CYC-001",
            etat=state.value,
            evenement=event.value,
            message=f"Transition interdite: {state.value} + {event.value}",
        )
    )


def _fix(etat: EtatDossier) -> NextFn:
    return lambda _: etat


def _acts(*actions: Action) -> ActionFn:
    return lambda _: actions


def _finalize(
    state: EtatDossier,
    event: Evenement,
    gardes: Gardes,
    etat_suivant: EtatDossier,
    actions: tuple[Action, ...],
) -> Transition:
    # EXG-CYC-031 : jamais REPORT_READY si pipeline incomplet
    if etat_suivant is EtatDossier.REPORT_READY and not gardes.pipeline_complet:
        etat_suivant = EtatDossier.CLOS_INCOMPLET
        actions = (
            PublierEtat(EtatDossier.CLOS_INCOMPLET),
            DossierClosIncomplet(motif="pipeline_incomplet"),
        )
    return Transition(
        etat_suivant=etat_suivant,
        actions=actions,
        journal=EnregistrementJournal(
            etat=state, evenement=event, horodatage=gardes.horodatage
        ),
    )


def _score_ok(g: Gardes) -> bool:
    return g.score_recalage >= g.seuil_recalage


def _score_ko(g: Gardes) -> bool:
    return g.score_recalage < g.seuil_recalage


def _actions_conforme(_: Gardes) -> tuple[Action, ...]:
    return (
        PublierEtat(EtatDossier.REPORT_READY),
        VerdictEtRapport(verdict=Verdict.CONFORME),
    )


def _actions_suspendu(_: Gardes) -> tuple[Action, ...]:
    return (
        PublierEtat(EtatDossier.REPORT_READY),
        VerdictSuspendu(motif="score_recalage_insuffisant"),
        VerdictEtRapport(verdict=Verdict.A_VERIFIER, detail="a_verifier"),
    )


def _actions_delai(_: Gardes) -> tuple[Action, ...]:
    # EXG-CYC-031 : clos incomplet, pas REPORT_READY « complet »
    return (
        PublierEtat(EtatDossier.CLOS_INCOMPLET),
        DossierClosIncomplet(motif="after_scan_timeout"),
    )


_TABLE: dict[tuple[EtatDossier, Evenement], list[Handler]] = {
    (EtatDossier.OUVERT, Evenement.DEMARRER_AVANT): [
        (_ok, _fix(EtatDossier.AVANT_EN_COURS), _acts(PublierEtat(EtatDossier.AVANT_EN_COURS))),
    ],
    (EtatDossier.AVANT_EN_COURS, Evenement.LIBERATION_LAVAGE): [
        (_ok, _fix(EtatDossier.WAITING_AFTER), _acts(PublierEtat(EtatDossier.WAITING_AFTER))),
    ],
    (EtatDossier.WAITING_AFTER, Evenement.RETOUR_IDENTIFIE): [
        (
            lambda g: g.dossier_avant_trouve,
            _fix(EtatDossier.WAITING_AFTER),
            _acts(ReprendreScanApres()),
        ),
    ],
    (EtatDossier.WAITING_AFTER, Evenement.DELAI_DEPASSE): [
        (_ok, _fix(EtatDossier.CLOS_INCOMPLET), _actions_delai),
    ],
    (EtatDossier.WAITING_AFTER, Evenement.SCAN_APRES): [
        (
            _ok,
            _fix(EtatDossier.AFTER_PROCESSING),
            _acts(PublierEtat(EtatDossier.AFTER_PROCESSING), Recalage()),
        ),
    ],
    (EtatDossier.AFTER_PROCESSING, Evenement.ANALYSE_TERMINEE): [
        (_ok, _fix(EtatDossier.COMPARING), _acts(PublierEtat(EtatDossier.COMPARING), Recalage())),
    ],
    (EtatDossier.COMPARING, Evenement.COMPARAISON_TERMINEE): [
        (_score_ok, _fix(EtatDossier.REPORT_READY), _actions_conforme),
        (_score_ko, _fix(EtatDossier.REPORT_READY), _actions_suspendu),
    ],
}


class DossierMachine:
    """Automate dossier (EXG-CYC-004) — plusieurs dossiers WAITING_AFTER simultanés possibles."""

    @staticmethod
    def step(state: EtatDossier, event: Evenement, gardes: Gardes) -> Transition:
        handlers = _TABLE.get((state, event))
        if not handlers:
            _interdit(state, event)
        for garde_fn, next_fn, actions_fn in handlers:
            if garde_fn(gardes):
                return _finalize(state, event, gardes, next_fn(gardes), actions_fn(gardes))
        _interdit(state, event)

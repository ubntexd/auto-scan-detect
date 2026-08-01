"""Machine à états §20 — fonction de transition pure.

`step_portique` / `step_dossier` : (état, événement, gardes déjà évaluées)
-> `Transition` (état suivant, actions à exécuter par l'appelant).

Deux automates DISTINCTS (EXG-CYC-004) : `PortiqueMachine` (EtatPortique) et
`DossierMachine` (EtatDossier). Aucune E/S, aucune horloge, aucun aléa.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from . import actions as act
from .enums import EtatDossier, EtatPortique, Evenement, PolitiqueDefaillance
from .erreurs import AnomalieLogicielle, TransitionInterdite
from .gardes import Gardes, conditions_lavage_reunies

Etat = EtatPortique | EtatDossier
_Predicat = Callable[[Gardes], bool]
_FabriqueActions = Callable[[Gardes], tuple[act.Action, ...]]


@dataclass(frozen=True)
class Transition:
    """Enregistrement journalisable (EXG-CYC-002) : état courant, événement,
    état suivant, actions, horodatage fourni par l'appelant."""

    etat_courant: Etat
    evenement: Evenement
    etat_suivant: Etat
    actions: tuple[act.Action, ...]
    horodatage: str

    @property
    def enregistrement(self) -> dict[str, str | tuple[str, ...]]:
        """Forme journalisable par l'appelant (jamais loguée ici)."""
        return {
            "etat_courant": self.etat_courant.value,
            "evenement": self.evenement.value,
            "etat_suivant": self.etat_suivant.value,
            "actions": tuple(type(a).__name__ for a in self.actions),
            "horodatage": self.horodatage,
        }


@dataclass(frozen=True)
class Ligne:
    """Une ligne de la matrice §20.2 : garde (déjà évaluée via `Gardes`),
    état suivant, fabrique d'actions."""

    garde_nom: str
    garde: _Predicat | None
    etat_suivant: Etat
    fabrique: _FabriqueActions


def _rien(_: Gardes) -> tuple[act.Action, ...]:
    return ()


def _fixe(*a: act.Action) -> _FabriqueActions:
    def fabrique(_: Gardes) -> tuple[act.Action, ...]:
        return a

    return fabrique


def _actions_politique(g: Gardes) -> tuple[act.Action, ...]:
    """EXG-CYC-021 + EXG-CYC-030 : application d'INSPECTION_FAILURE_POLICY
    quand les conditions EXG-CYC-020 ne sont pas réunies."""
    communes: tuple[act.Action, ...] = (
        act.DeclarerModeDegrade(),
        act.AppliquerPolitique(g.politique),
    )
    if g.politique is PolitiqueDefaillance.BLOCK:
        return communes + (act.RefuserLavage(),)
    if g.politique is PolitiqueDefaillance.DEGRADED:
        return communes + (
            act.AutoriserLavageInspectionPartielle(),
            act.MarquerInspectionPartielle(),
        )
    # BYPASS
    return communes + (
        act.AutoriserLavageSansInspection(),
        act.JournaliserBypass(),
    )


# ---------------------------------------------------------------------------
# Matrice du portique (§20.2 — transcription intégrale, EXG-CYC-001)
# ---------------------------------------------------------------------------

_P = EtatPortique
_E = Evenement

_REGLES_PORTIQUE: dict[tuple[EtatPortique, Evenement], tuple[Ligne, ...]] = {
    (_P.OFFLINE, _E.MISE_SOUS_TENSION): (
        Ligne("—", None, _P.STARTING, _fixe(act.DemarrerServices())),
    ),
    (_P.STARTING, _E.SERVICES_DEMARRES): (
        Ligne("—", None, _P.SELF_TEST, _fixe(act.LancerAutotest())),
    ),
    (_P.SELF_TEST, _E.AUTOTEST_OK): (
        # « publier_etat » : PublierEtat est ajoutée à tout changement d'état.
        Ligne("tous sous-systèmes nominaux", None, _P.READY, _rien),
    ),
    (_P.SELF_TEST, _E.AUTOTEST_PARTIEL): (
        Ligne(
            "sous-système non critique KO",
            None,
            _P.DEGRADED,
            _fixe(
                act.Alerte("NON_CRITIQUE"),
                act.DeclarerCapaciteReduite(),
                act.DeclarerModeDegrade(),  # EXG-CYC-030
            ),
        ),
    ),
    (_P.SELF_TEST, _E.AUTOTEST_KO): (
        Ligne(
            "sous-système critique KO",
            None,
            _P.FAULT,
            _fixe(act.Alerte("CRITIQUE")),
        ),
    ),
    (_P.READY, _E.DETECTION_APPROCHE): (
        Ligne(
            "aucun cycle en cours",
            lambda g: g.aucun_cycle_en_cours,
            _P.VEHICLE_APPROACH,
            _fixe(act.CreerDossier()),
        ),
    ),
    (_P.VEHICLE_APPROACH, _E.VEHICULE_EN_ZONE): (
        Ligne(
            "un seul véhicule",
            lambda g: g.un_seul_vehicule,
            _P.POSITIONING,
            _fixe(act.GuidageConducteur()),
        ),
    ),
    (_P.VEHICLE_APPROACH, _E.DEUX_VEHICULES): (
        Ligne("—", None, _P.REPOSITION, _fixe(act.MessageSeparation())),
    ),
    (_P.POSITIONING, _E.ARRET_DETECTE): (
        Ligne("—", None, _P.POSITION_CHECK, _fixe(act.MesurerPose())),
    ),
    (_P.POSITION_CHECK, _E.POSE_CONFORME): (
        Ligne("tolérances EXG-PHY-040", None, _P.STABILITY_CHECK, _rien),
    ),
    (_P.POSITION_CHECK, _E.POSE_NON_CONFORME): (
        Ligne(
            "essais < 2",
            lambda g: g.essais_positionnement < 2,
            _P.REPOSITION,
            _fixe(act.ConsigneConducteur("REPOSITIONNEMENT_DEMANDE")),
        ),
        Ligne(
            "essais ≥ 2",
            lambda g: g.essais_positionnement >= 2,
            _P.SCANNING_SWEEP,
            # EXG-PHY-043 : poursuite avec marquage
            _fixe(act.MarquerPositionnementNonConforme()),
        ),
    ),
    (_P.STABILITY_CHECK, _E.STABLE): (
        Ligne("EXG-PHY-044", None, _P.SCANNING_SWEEP, _fixe(act.ArmerTerminaux())),
    ),
    (_P.STABILITY_CHECK, _E.INSTABLE): (
        Ligne(
            "essais < 3",
            lambda g: g.essais_stabilite < 3,
            _P.STABILITY_CHECK,
            _fixe(act.ConsigneConducteur("MOTEUR_COUPE")),
        ),
        Ligne(
            "essais ≥ 3",
            lambda g: g.essais_stabilite >= 3,
            _P.RETRY,
            _fixe(act.DeclarerIncident("INSTABILITE_PERSISTANTE")),
        ),
    ),
    (_P.SCANNING_SWEEP, _E.SEQUENCE_TERMINEE): (
        Ligne("—", None, _P.SWEEP_PROCESSING, _fixe(act.TransfererFond())),
    ),
    (_P.SWEEP_PROCESSING, _E.QUALITE_CONFORME): (
        Ligne("EXG-QLT-*", None, _P.SCANNING_TARGET, _fixe(act.EtablirListeZones())),
    ),
    (_P.SWEEP_PROCESSING, _E.QUALITE_INSUFFISANTE): (
        Ligne(
            "essais < 2",
            lambda g: g.essais_qualite < 2,
            _P.RETRY,
            _fixe(act.ReprendreSequence()),
        ),
        Ligne(
            "essais ≥ 2",
            lambda g: g.essais_qualite >= 2,
            _P.SCAN_COMPLETE,
            _fixe(act.MarquerDossierIncomplet()),  # EXG-CYC-031
        ),
    ),
    (_P.SCANNING_TARGET, _E.SEQUENCE_TERMINEE): (
        Ligne("—", None, _P.SCAN_COMPLETE, _rien),
    ),
    (_P.SCANNING_TARGET, _E.AUCUNE_ZONE): (
        Ligne("liste vide", None, _P.SCAN_COMPLETE, _rien),
    ),
    (_P.SCAN_COMPLETE, _E.SCAN_AVANT): (
        Ligne("—", None, _P.BEFORE_PROCESSING, _fixe(act.LancerAnalyseIA())),
    ),
    # Ligne mixte « SCAN_COMPLETE | scan_apres | — | (dossier) AFTER_PROCESSING » :
    # côté dossier : WAITING_AFTER -> AFTER_PROCESSING (voir _REGLES_DOSSIER) ;
    # côté portique : libération -> READY (EXG-CYC-004, cf. QUESTIONS.md Q1).
    (_P.SCAN_COMPLETE, _E.SCAN_APRES): (
        Ligne(
            "—",
            None,
            _P.READY,
            _fixe(act.LancerAnalyseIA(), act.LibererPortique()),
        ),
    ),
    (_P.BEFORE_PROCESSING, _E.ANALYSE_TERMINEE): (
        Ligne(
            "conditions EXG-CYC-020",
            conditions_lavage_reunies,
            _P.WASH_AUTHORIZED,
            _fixe(act.NotifierRohanWash()),
        ),
        Ligne(
            "conditions non réunies",
            lambda g: not conditions_lavage_reunies(g),
            _P.DEGRADED,
            _actions_politique,
        ),
    ),
    (_P.WASH_AUTHORIZED, _E.VEHICULE_SORTI): (
        # dossier -> WAITING_AFTER côté DossierMachine
        Ligne("—", None, _P.READY, _fixe(act.LibererPortique())),
    ),
    # Amendement SA-1 (audit tour 2, cf. QUESTIONS.md) : sortie de l'impasse
    # DEGRADED après un lavage autorisé en politique DEGRADED/BYPASS.
    (_P.DEGRADED, _E.VEHICULE_SORTI): (
        Ligne("—", None, _P.READY, _fixe(act.LibererPortique())),
    ),
    # Ligne mixte « (dossier) WAITING_AFTER | retour_identifie | dossier avant
    # trouvé | POSITIONING (portique) » : côté portique le retour est reçu en
    # READY (cf. QUESTIONS.md Q2).
    (_P.READY, _E.RETOUR_IDENTIFIE): (
        Ligne(
            "dossier avant trouvé",
            lambda g: g.dossier_avant_trouve,
            _P.POSITIONING,
            _fixe(act.ReprendreScanApres(), act.GuidageConducteur()),
        ),
    ),
    (_P.EMERGENCY_STOP, _E.REARMEMENT_MANUEL): (
        Ligne(
            "acquittement opérateur",
            lambda g: g.acquittement_operateur,
            _P.SELF_TEST,
            _fixe(act.LancerAutotestComplet()),
        ),
    ),
}

# « tout état | arret_urgence | — | EMERGENCY_STOP | coupure matérielle »
# « tout état | demande_maintenance | aucun cycle actif | MAINTENANCE | — »
# Q5 DÉCIDÉ (audit tour 2) : demande_maintenance est INTERDITE depuis
# EMERGENCY_STOP (le réarmement acquitté DOIT précéder — EXG-SEC-004) et
# depuis OFFLINE (système hors tension).
_SANS_MAINTENANCE = frozenset({_P.EMERGENCY_STOP, _P.OFFLINE})
for _etat in EtatPortique:
    _REGLES_PORTIQUE[(_etat, _E.ARRET_URGENCE)] = (
        Ligne("—", None, _P.EMERGENCY_STOP, _fixe(act.CouperMateriel())),
    )
    if _etat not in _SANS_MAINTENANCE:
        _REGLES_PORTIQUE[(_etat, _E.DEMANDE_MAINTENANCE)] = (
            Ligne(
                "aucun cycle actif",
                lambda g: g.aucun_cycle_actif,
                _P.MAINTENANCE,
                _rien,
            ),
        )

# ---------------------------------------------------------------------------
# Matrice du dossier (états EtatDossier — automate distinct, EXG-CYC-004)
# ---------------------------------------------------------------------------

_D = EtatDossier

_REGLES_DOSSIER: dict[tuple[EtatDossier, Evenement], tuple[Ligne, ...]] = {
    # Miroir dossier de « SCAN_COMPLETE | scan_avant | -> BEFORE_PROCESSING » :
    # le dossier passe en analyse du scan avant (cf. QUESTIONS.md Q3).
    (_D.OUVERT, _E.SCAN_AVANT): (
        Ligne("—", None, _D.AVANT_EN_COURS, _fixe(act.LancerAnalyseIA())),
    ),
    # Miroir dossier de « WASH_AUTHORIZED | vehicule_sorti | -> READY ;
    # dossier -> WAITING_AFTER | libération ».
    (_D.AVANT_EN_COURS, _E.VEHICULE_SORTI): (
        Ligne("—", None, _D.WAITING_AFTER, _fixe(act.LibererPortique())),
    ),
    # « SCAN_COMPLETE | scan_apres | — | (dossier) AFTER_PROCESSING | analyse IA »
    (_D.WAITING_AFTER, _E.SCAN_APRES): (
        Ligne("—", None, _D.AFTER_PROCESSING, _fixe(act.LancerAnalyseIA())),
    ),
    # « (dossier) WAITING_AFTER | delai_depasse | > AFTER_SCAN_TIMEOUT |
    #   REPORT_READY | dossier clos incomplet » — implémenté vers
    # CLOS_INCOMPLET (EXG-CYC-031 + énumération du contrat, cf. QUESTIONS.md Q4).
    (_D.WAITING_AFTER, _E.DELAI_DEPASSE): (
        Ligne(
            "> AFTER_SCAN_TIMEOUT",
            lambda g: g.delai_apres_timeout_depasse,
            _D.CLOS_INCOMPLET,
            _fixe(act.CloreDossierIncomplet(), act.MarquerDossierIncomplet()),
        ),
    ),
    (_D.AFTER_PROCESSING, _E.ANALYSE_TERMINEE): (
        Ligne("—", None, _D.COMPARING, _fixe(act.Recaler())),
    ),
    (_D.COMPARING, _E.COMPARAISON_TERMINEE): (
        Ligne(
            "score recalage < seuil",
            lambda g: not g.score_recalage_suffisant,
            _D.REPORT_READY,
            # EXG-GEN-011 : verdict suspendu, jamais affirmatif
            _fixe(
                act.EmettreVerdictSuspendu(motif="SCORE_RECALAGE_INSUFFISANT"),
                act.GenererRapport(),
            ),
        ),
        Ligne(
            "score ≥ seuil mais dossier incomplet",
            lambda g: g.score_recalage_suffisant and not g.dossier_complet,
            _D.REPORT_READY,
            # EXG-CYC-031 : un dossier marqué incomplet ne produit JAMAIS
            # un verdict affirmatif (audit tour 2)
            _fixe(
                act.EmettreVerdictSuspendu(motif="DOSSIER_INCOMPLET"),
                act.GenererRapport(),
            ),
        ),
        Ligne(
            "score recalage ≥ seuil et dossier complet",
            lambda g: g.score_recalage_suffisant and g.dossier_complet,
            _D.REPORT_READY,
            _fixe(act.EmettreVerdict(), act.GenererRapport()),
        ),
    ),
}

# Couples légaux exposés pour la propriété inverse (tests exhaustifs).
PAIRES_LEGALES_PORTIQUE = frozenset(_REGLES_PORTIQUE)
PAIRES_LEGALES_DOSSIER = frozenset(_REGLES_DOSSIER)


def _step(
    automate: str,
    regles: dict[tuple[Etat, Evenement], tuple[Ligne, ...]],
    etat: Etat,
    evenement: Evenement,
    gardes: Gardes,
) -> Transition:
    lignes = regles.get((etat, evenement))
    if lignes is None:
        raise TransitionInterdite(
            AnomalieLogicielle(
                code="TRANSITION_INTERDITE",
                automate=automate,
                etat=etat.value,
                evenement=evenement.value,
                horodatage=gardes.horodatage,
                detail="couple (état, événement) absent de la matrice §20.2",
            )
        )
    for ligne in lignes:
        if ligne.garde is None or ligne.garde(gardes):
            suites = ligne.fabrique(gardes)
            if ligne.etat_suivant != etat:
                # EXG-CYC-003 : publication à chaque changement d'état.
                suites = suites + (act.PublierEtat(ligne.etat_suivant.value),)
            return Transition(
                etat_courant=etat,
                evenement=evenement,
                etat_suivant=ligne.etat_suivant,
                actions=suites,
                horodatage=gardes.horodatage,
            )
    raise TransitionInterdite(
        AnomalieLogicielle(
            code="TRANSITION_INTERDITE",
            automate=automate,
            etat=etat.value,
            evenement=evenement.value,
            horodatage=gardes.horodatage,
            detail="aucune garde de la matrice §20.2 n'est satisfaite",
        )
    )


def step_portique(
    etat: EtatPortique, evenement: Evenement, gardes: Gardes
) -> Transition:
    """Fonction de transition pure de l'automate du portique."""
    if not isinstance(etat, EtatPortique):
        raise TypeError(f"état portique attendu, reçu {etat!r}")
    if not isinstance(evenement, Evenement):
        raise TypeError(f"événement attendu (Evenement), reçu {evenement!r}")
    return _step("PORTIQUE", _REGLES_PORTIQUE, etat, evenement, gardes)


def step_dossier(
    etat: EtatDossier, evenement: Evenement, gardes: Gardes
) -> Transition:
    """Fonction de transition pure de l'automate du dossier."""
    if not isinstance(etat, EtatDossier):
        raise TypeError(f"état dossier attendu, reçu {etat!r}")
    if not isinstance(evenement, Evenement):
        raise TypeError(f"événement attendu (Evenement), reçu {evenement!r}")
    return _step("DOSSIER", _REGLES_DOSSIER, etat, evenement, gardes)


@dataclass
class PortiqueMachine:
    """Enveloppe d'état minimale au-dessus de `step_portique` (toujours pure :
    aucune E/S ; les actions retournées ne sont jamais exécutées)."""

    etat: EtatPortique = EtatPortique.OFFLINE
    journal: list[Transition] = field(default_factory=list)

    def traiter(self, evenement: Evenement, gardes: Gardes) -> Transition:
        transition = step_portique(self.etat, evenement, gardes)
        self.etat = transition.etat_suivant
        self.journal.append(transition)
        return transition


@dataclass
class DossierMachine:
    """Cycle de vie d'un dossier — automate distinct du portique
    (EXG-CYC-004) ; plusieurs instances peuvent être simultanément en
    WAITING_AFTER."""

    etat: EtatDossier = EtatDossier.OUVERT
    journal: list[Transition] = field(default_factory=list)

    def traiter(self, evenement: Evenement, gardes: Gardes) -> Transition:
        transition = step_dossier(self.etat, evenement, gardes)
        self.etat = transition.etat_suivant
        self.journal.append(transition)
        return transition

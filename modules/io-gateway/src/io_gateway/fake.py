"""`FakeSiteIO` — fake scriptable de `SiteIO`, en horloge STRICTEMENT logique.

Aucun temps réel : pas de time, pas de sleep, pas de thread. Le temps
n'avance que par ``advance_to(t_ms)``. Le scénario est une séquence
``(t_ms, événement)`` rejouée à l'identique (déterminisme total).

Scriptabilité :
- scénario temporel d'événements (constructeur) ;
- réponses de l'automate barrière programmables (``reponses_barriere``,
  file FIFO prioritaire) ;
- injection de défauts : ``injecter_defaut_barriere()`` (l'automate
  répond DEFAUT), ``injecter_capteur_muet(t_debut, t_fin)`` (les
  événements de la fenêtre sont supprimés et journalisés comme tels).
  Un événement ``BarrierFault`` délivré met aussi l'automate en défaut.

Le journal (``journal``) enregistre tout ; il est la source de vérité
des tests de contrat et de l'oracle de rejeu.
"""

from __future__ import annotations

import dataclasses
from collections import deque
from typing import Iterator, Sequence

from .barriere import ActionBarriere, ReponseAutomate
from .evenements import BarrierFault, EvenementSite
from .journal import CategorieJournal, EntreeJournal
from .messages import MessageAfficheur


class FakeSiteIO:
    """Implémentation scriptable de ``SiteIO`` pour les tests.

    ``scenario`` : séquence de couples ``(t_ms, EvenementSite)``, aux
    horodatages croissants au sens large. L'événement délivré porte le
    ``t_ms`` du scénario (estampillage unique, source de vérité).
    """

    def __init__(
        self,
        scenario: Sequence[tuple[int, EvenementSite]] = (),
        reponses_barriere: Sequence[ReponseAutomate] = (),
    ) -> None:
        estampilles: list[EvenementSite] = []
        t_precedent = 0
        for i, item in enumerate(scenario):
            try:
                t_ms, evenement = item
            except (TypeError, ValueError) as exc:
                raise TypeError(
                    f"scenario[{i}] doit être un couple (t_ms, EvenementSite)"
                ) from exc
            if not isinstance(t_ms, int) or isinstance(t_ms, bool):
                raise TypeError(f"scenario[{i}] : t_ms doit être un int")
            if t_ms < 0:
                raise ValueError(f"scenario[{i}] : t_ms doit être >= 0")
            if not isinstance(evenement, EvenementSite):
                raise TypeError(
                    f"scenario[{i}] : {type(evenement).__name__} "
                    "n'est pas un EvenementSite"
                )
            if t_ms < t_precedent:
                raise ValueError(
                    f"scenario[{i}] : horodatages non croissants "
                    f"({t_ms} < {t_precedent})"
                )
            t_precedent = t_ms
            estampilles.append(dataclasses.replace(evenement, t_ms=t_ms))

        for i, reponse in enumerate(reponses_barriere):
            if not isinstance(reponse, ReponseAutomate):
                raise TypeError(
                    f"reponses_barriere[{i}] doit être une ReponseAutomate"
                )

        self._a_venir: deque[EvenementSite] = deque(estampilles)
        self._reponses_barriere: deque[ReponseAutomate] = deque(
            reponses_barriere
        )
        self._t_ms = 0
        self._defaut_barriere = False
        self._fenetres_muettes: list[tuple[int, "int | None"]] = []
        self._journal: list[EntreeJournal] = []

    # ------------------------------------------------------------------
    # Horloge logique
    # ------------------------------------------------------------------

    @property
    def t_ms(self) -> int:
        """Horloge logique courante (ms)."""
        return self._t_ms

    def advance_to(self, t_ms: int) -> None:
        """Avance l'horloge logique jusqu'à ``t_ms`` (monotone)."""
        if not isinstance(t_ms, int) or isinstance(t_ms, bool):
            raise TypeError("t_ms doit être un int")
        if t_ms < self._t_ms:
            raise ValueError(
                f"horloge logique monotone : {t_ms} < {self._t_ms}"
            )
        self._t_ms = t_ms

    # ------------------------------------------------------------------
    # Contrat SiteIO
    # ------------------------------------------------------------------

    def evenements(self) -> Iterator[EvenementSite]:
        """Délivre les événements d'horodatage <= horloge courante, dans
        l'ordre du scénario, chacun UNE seule fois. Les événements d'une
        fenêtre « capteur muet » sont supprimés (et journalisés)."""
        delivres: list[EvenementSite] = []
        while self._a_venir and self._a_venir[0].t_ms <= self._t_ms:
            evenement = self._a_venir.popleft()
            if self._est_muet(evenement.t_ms):
                self._journal.append(
                    EntreeJournal(
                        t_ms=evenement.t_ms,
                        categorie=CategorieJournal.EVENEMENT_SUPPRIME,
                        action=type(evenement).__name__,
                        detail=evenement,
                    )
                )
                continue
            if isinstance(evenement, BarrierFault):
                self._defaut_barriere = True
            self._journal.append(
                EntreeJournal(
                    t_ms=evenement.t_ms,
                    categorie=CategorieJournal.EVENEMENT_DELIVRE,
                    action=type(evenement).__name__,
                    detail=evenement,
                )
            )
            delivres.append(evenement)
        return iter(delivres)

    def display(self, message: MessageAfficheur) -> None:
        """Affiche un message EXG-CAP-015 (texte + pictogramme)."""
        if not isinstance(message, MessageAfficheur):
            raise TypeError(
                "display attend un MessageAfficheur "
                f"(reçu {type(message).__name__})"
            )
        self._journal.append(
            EntreeJournal(
                t_ms=self._t_ms,
                categorie=CategorieJournal.COMMANDE,
                action="display",
                detail=message.name,
            )
        )

    def barrier_request(self, action: ActionBarriere) -> ReponseAutomate:
        """Soumet la demande à l'automate simulé (EXG-CAP-021).

        Réponse : la file ``reponses_barriere`` est prioritaire (script
        explicite) ; à défaut, DEFAUT si la barrière est en défaut,
        sinon ACCEPTE."""
        if not isinstance(action, ActionBarriere):
            raise TypeError(
                "barrier_request attend une ActionBarriere "
                f"(reçu {type(action).__name__})"
            )
        if self._reponses_barriere:
            reponse = self._reponses_barriere.popleft()
        elif self._defaut_barriere:
            reponse = ReponseAutomate.DEFAUT
        else:
            reponse = ReponseAutomate.ACCEPTE
        self._journal.append(
            EntreeJournal(
                t_ms=self._t_ms,
                categorie=CategorieJournal.COMMANDE,
                action="barrier_request",
                detail=(action.name, reponse.name),
            )
        )
        return reponse

    def beep(self) -> None:
        """Signal sonore bref (EXG-CAP-017)."""
        self._journal.append(
            EntreeJournal(
                t_ms=self._t_ms,
                categorie=CategorieJournal.COMMANDE,
                action="beep",
            )
        )

    # ------------------------------------------------------------------
    # Injection de défauts (scriptable)
    # ------------------------------------------------------------------

    def injecter_defaut_barriere(self) -> None:
        """Met l'automate barrière en défaut : les demandes suivantes
        reçoivent DEFAUT (hors réponses explicitement scriptées)."""
        self._defaut_barriere = True
        self._journal.append(
            EntreeJournal(
                t_ms=self._t_ms,
                categorie=CategorieJournal.INJECTION,
                action="defaut_barriere",
            )
        )

    def injecter_capteur_muet(
        self, t_debut_ms: int, t_fin_ms: "int | None" = None
    ) -> None:
        """Rend les capteurs muets sur ``[t_debut_ms, t_fin_ms]`` (fin
        incluse ; ``None`` = jusqu'à la fin du scénario) : les événements
        de la fenêtre ne sont PAS délivrés, mais journalisés comme
        supprimés. À déclarer avant la consommation de la fenêtre."""
        if not isinstance(t_debut_ms, int) or isinstance(t_debut_ms, bool):
            raise TypeError("t_debut_ms doit être un int")
        if t_fin_ms is not None and (
            not isinstance(t_fin_ms, int) or isinstance(t_fin_ms, bool)
        ):
            raise TypeError("t_fin_ms doit être un int ou None")
        if t_debut_ms < 0:
            raise ValueError(f"t_debut_ms doit être >= 0 (reçu {t_debut_ms})")
        if t_fin_ms is not None and t_fin_ms < t_debut_ms:
            raise ValueError("t_fin_ms doit être >= t_debut_ms")
        self._fenetres_muettes.append((t_debut_ms, t_fin_ms))
        self._journal.append(
            EntreeJournal(
                t_ms=self._t_ms,
                categorie=CategorieJournal.INJECTION,
                action="capteur_muet",
                detail=(t_debut_ms, t_fin_ms),
            )
        )

    def _est_muet(self, t_ms: int) -> bool:
        return any(
            debut <= t_ms and (fin is None or t_ms <= fin)
            for debut, fin in self._fenetres_muettes
        )

    # ------------------------------------------------------------------
    # Journal consultable
    # ------------------------------------------------------------------

    @property
    def journal(self) -> tuple[EntreeJournal, ...]:
        """Copie gelée du journal complet (ordre chronologique d'écriture)."""
        return tuple(self._journal)

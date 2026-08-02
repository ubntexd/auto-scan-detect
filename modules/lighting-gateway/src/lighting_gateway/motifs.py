"""Motifs d'éclairage — `Pattern` et énumérations du contrat.

`Modalite` transcrit l'énumération du contrat
(`contracts/schemas/enums.schema.json`, $defs.Modalite) — source unique
des types métier : la parité est vérifiée par un test de contrat.

Validation (EXG-ECL-020, EXG-ECL-021) :

- ``STRUCTUREE_H`` / ``STRUCTUREE_V`` : ``orientation`` (cohérente avec
  la modalité), ``index_phase`` (0–3, décalage de phase π/2) et
  ``periode_mm`` (0 < p ≤ 40) sont OBLIGATOIRES ;
- toute autre modalité : ces trois champs sont INTERDITS.

Toute violation est une `ValueError` à la construction : un `Pattern`
existant est toujours valide.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass

#: Période maximale du motif sinusoïdal sur la surface du panneau (mm).
#: EXG-ECL-020 — valeur validée, non paramétrable.
PERIODE_MAX_MM = 40.0

#: Nombre de phases par orientation (décalées de π/2) — EXG-ECL-021.
NB_PHASES = 4


class Modalite(enum.Enum):
    """Modalités d'éclairage (contrat `enums.schema.json`)."""

    DIFFUSE_POLARISEE = "DIFFUSE_POLARISEE"
    RASANTE_GAUCHE = "RASANTE_GAUCHE"
    RASANTE_DROITE = "RASANTE_DROITE"
    STRUCTUREE_H = "STRUCTUREE_H"
    STRUCTUREE_V = "STRUCTUREE_V"
    CONTEXTE = "CONTEXTE"


#: Modalités structurées (déflectométrie, §16.5).
MODALITES_STRUCTUREES = frozenset({Modalite.STRUCTUREE_H, Modalite.STRUCTUREE_V})


class Orientation(enum.Enum):
    """Orientation des bandes structurées (EXG-ECL-022)."""

    H = "H"
    V = "V"


#: Orientation imposée par chaque modalité structurée.
ORIENTATION_PAR_MODALITE = {
    Modalite.STRUCTUREE_H: Orientation.H,
    Modalite.STRUCTUREE_V: Orientation.V,
}


class Panneau(enum.Enum):
    """Postes d'éclairage (§16.2)."""

    LATERAL_GAUCHE = "LATERAL_GAUCHE"
    LATERAL_DROIT = "LATERAL_DROIT"
    SUPERIEUR = "SUPERIEUR"
    BARRE_RASANTE_GAUCHE = "BARRE_RASANTE_GAUCHE"
    BARRE_RASANTE_DROITE = "BARRE_RASANTE_DROITE"
    EXTREMITE_AVANT = "EXTREMITE_AVANT"
    EXTREMITE_ARRIERE = "EXTREMITE_ARRIERE"


#: Panneaux diffus/zébrés (fonction « Diffus, zébré » du §16.2).
_PANNEAUX_SURFACIQUES = frozenset(
    {
        Panneau.LATERAL_GAUCHE,
        Panneau.LATERAL_DROIT,
        Panneau.SUPERIEUR,
        Panneau.EXTREMITE_AVANT,
        Panneau.EXTREMITE_ARRIERE,
    }
)

#: Panneaux dont dépend chaque modalité (mode dégradé §25 : un panneau
#: en défaut rend indisponibles les modalités qui en dépendent).
#: Lecture documentée dans QUESTIONS.md (Q2).
PANNEAUX_PAR_MODALITE: dict[Modalite, frozenset[Panneau]] = {
    Modalite.DIFFUSE_POLARISEE: _PANNEAUX_SURFACIQUES,
    Modalite.RASANTE_GAUCHE: frozenset({Panneau.BARRE_RASANTE_GAUCHE}),
    Modalite.RASANTE_DROITE: frozenset({Panneau.BARRE_RASANTE_DROITE}),
    Modalite.STRUCTUREE_H: _PANNEAUX_SURFACIQUES,
    Modalite.STRUCTUREE_V: _PANNEAUX_SURFACIQUES,
    Modalite.CONTEXTE: frozenset(),
}


@dataclass(frozen=True, slots=True)
class Pattern:
    """Motif d'éclairage demandé au contrôleur.

    Immuable et validé à la construction : ``orientation``,
    ``index_phase`` et ``periode_mm`` sont obligatoires (et bornés) pour
    ``STRUCTUREE_*``, interdits pour toute autre modalité.
    """

    modalite: Modalite
    orientation: Orientation | None = None
    index_phase: int | None = None
    periode_mm: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.modalite, Modalite):
            raise ValueError(f"modalite invalide : {self.modalite!r}")
        if self.modalite in MODALITES_STRUCTUREES:
            self._valider_structuree()
        else:
            self._valider_non_structuree()

    def _valider_structuree(self) -> None:
        attendue = ORIENTATION_PAR_MODALITE[self.modalite]
        if self.orientation is None:
            raise ValueError(
                f"{self.modalite.value} : orientation obligatoire (EXG-ECL-022)"
            )
        if self.orientation is not attendue:
            raise ValueError(
                f"{self.modalite.value} : orientation {self.orientation.value!r} "
                f"incohérente (attendue : {attendue.value!r})"
            )
        if self.index_phase is None:
            raise ValueError(
                f"{self.modalite.value} : index_phase obligatoire (EXG-ECL-021)"
            )
        if not isinstance(self.index_phase, int) or isinstance(self.index_phase, bool):
            raise ValueError(f"index_phase doit être un entier : {self.index_phase!r}")
        if not 0 <= self.index_phase < NB_PHASES:
            raise ValueError(
                f"index_phase hors de 0–{NB_PHASES - 1} : {self.index_phase} "
                "(EXG-ECL-021)"
            )
        if self.periode_mm is None:
            raise ValueError(
                f"{self.modalite.value} : periode_mm obligatoire (EXG-ECL-020)"
            )
        if not isinstance(self.periode_mm, (int, float)) or isinstance(
            self.periode_mm, bool
        ):
            raise ValueError(f"periode_mm doit être un nombre : {self.periode_mm!r}")
        if not 0 < float(self.periode_mm) <= PERIODE_MAX_MM:
            raise ValueError(
                f"periode_mm hors de ]0 ; {PERIODE_MAX_MM:g}] mm : "
                f"{self.periode_mm} (EXG-ECL-020)"
            )

    def _valider_non_structuree(self) -> None:
        interdits = {
            "orientation": self.orientation,
            "index_phase": self.index_phase,
            "periode_mm": self.periode_mm,
        }
        renseignes = sorted(nom for nom, val in interdits.items() if val is not None)
        if renseignes:
            raise ValueError(
                f"{self.modalite.value} : champ(s) interdit(s) hors "
                f"STRUCTUREE_* : {', '.join(renseignes)}"
            )

    @property
    def panneaux(self) -> frozenset[Panneau]:
        """Panneaux dont dépend ce motif (§25)."""
        return PANNEAUX_PAR_MODALITE[self.modalite]


def diffuse() -> Pattern:
    return Pattern(Modalite.DIFFUSE_POLARISEE)


def rasante_gauche() -> Pattern:
    return Pattern(Modalite.RASANTE_GAUCHE)


def rasante_droite() -> Pattern:
    return Pattern(Modalite.RASANTE_DROITE)


def structuree(orientation: Orientation, index_phase: int, periode_mm: float = 40.0) -> Pattern:
    modalite = (
        Modalite.STRUCTUREE_H if orientation is Orientation.H else Modalite.STRUCTUREE_V
    )
    return Pattern(modalite, orientation, index_phase, periode_mm)


def sequence_balayage(periode_mm: float = 40.0) -> tuple[Pattern, ...]:
    """Séquence de balayage §21.1 : les 13 états d'éclairage confirmés,
    dans l'ordre, un par acquisition (EXG-ECL-004 : confirmation avant
    CHAQUE acquisition).

    Étape 1 (3 images en bracketing −2/0/+2 EV) : le bracketing est une
    variation d'EXPOSITION des terminaux, pas d'éclairage — le motif
    DIFFUSE est commuté une fois puis reste stable ; il est re-confirmé
    avant chacune des 3 acquisitions (lecture documentée dans
    QUESTIONS.md, Q1). Puis 2 rasantes, 4 phases H, 4 phases V = 13.
    """
    return (
        # Étape 1 — diffuse, 1 commutation + 2 confirmations de stabilité.
        diffuse(),
        diffuse(),
        diffuse(),
        # Étapes 2 et 3 — rasantes gauche puis droite.
        rasante_gauche(),
        rasante_droite(),
        # Étape 4 — structurée horizontale, 4 phases.
        *(structuree(Orientation.H, i, periode_mm) for i in range(NB_PHASES)),
        # Étape 5 — structurée verticale, 4 phases.
        *(structuree(Orientation.V, i, periode_mm) for i in range(NB_PHASES)),
    )

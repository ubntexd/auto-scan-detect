"""Types d'entrée/sortie du module qc (§24)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .statuts import StatutVue


@dataclass(frozen=True)
class MetaVue:
    """Métadonnées accompagnant une vue.

    - `donnees` : octets bruts du fichier image, passés en paramètre —
      le module ne fait AUCUNE E/S fichier ; le sha256 est recalculé sur
      ces bytes et comparé à `sha256_annonce`.
    - `reference` : image de référence (optique propre) pour le contrôle
      « optique masquée/souillée » ; None → contrôle non exécuté.
    """

    nom_vue: str
    iso: int | None = None
    sha256_annonce: str | None = None
    donnees: bytes | None = None
    reference: np.ndarray | None = None


@dataclass(frozen=True)
class ResultatQc:
    """Résultat du contrôle d'une vue.

    `controles` : {nom_controle: valeur_mesuree} — chaque contrôle
    exécuté laisse sa mesure, même quand il passe (EXG-QLT-012).
    """

    nom_vue: str
    statut: StatutVue
    controles: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ResultatSequence:
    """Résultat du contrôle de séquence de vues (§24.1).

    - `manquantes`   : vues attendues jamais reçues (ordre des attendues) ;
    - `doublons`     : vues reçues plus d'une fois — aucune tolérance ;
    - `inattendues`  : vues reçues hors de la liste attendue (perte d'index).
    """

    manquantes: tuple[str, ...]
    doublons: tuple[str, ...]
    inattendues: tuple[str, ...]
    conforme: bool


@dataclass(frozen=True)
class StatutDossier:
    """Statut de complétude/certifiabilité d'un dossier (EXG-QLT-011).

    Une vue OBLIGATOIRE INVALIDE ou manquante → dossier non complet et
    non certifiable. Une vue obligatoire A_REPRENDRE → dossier complet
    mais non certifiable tant qu'elle n'est pas reprise (cf. QUESTIONS.md).
    """

    complet: bool
    certifiable: bool
    vues_manquantes: tuple[str, ...]
    vues_invalides: tuple[str, ...]
    vues_a_reprendre: tuple[str, ...]

"""Configuration du recalage — TOUS les seuils vivent ici (§28, §9.3).

Aucun seuil n'est codé en dur ailleurs dans le module. Les valeurs
marquées [DÉFAUT] viennent du CDC (EXG-PHY-048) ; les autres sont
provisoires et seront recalées en TP (cf. QUESTIONS.md).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RecalageConfig:
    #: Nombre minimal de points appariés pour tenter une estimation.
    #: En dessous → NON_COMPARABLE (cas dégénéré, jamais d'exception).
    n_points_min: int = 3
    #: Fraction des points écartés comme aberrants lors de l'estimation
    #: (écrêtage par résidu décroissant, moindres carrés ré-itérés).
    fraction_aberrants: float = 0.2
    #: Nombre de passes d'écrêtage (ré-estimation après chaque passe).
    iterations_ecretage: int = 3
    #: Résidu RMS (px) au-delà duquel le recalage est déclaré explosif
    #: → NON_COMPARABLE avec motif explicite.
    residu_max_px: float = 20.0
    #: Échelle de normalisation du résidu RMS pour le score EXG-IA-032 :
    #: score = 1 / (1 + residu_rms_px / residu_reference_px).
    #: Strictement décroissant avec le résidu, 1 à résidu nul.
    residu_reference_px: float = 5.0
    #: Score minimal pour que la face soit comparable ; en dessous le
    #: verdict comparatif est suspendu → NON_COMPARABLE (EXG-IA-033).
    seuil_score: float = 0.5
    #: Appariement de zones : distance maximale entre centre transformé
    #: (avant) et centre observé (après), en millimètres (EXG-IA-034).
    seuil_appariement_mm: float = 30.0
    #: Conversion pixel → millimètre (GSD balayage). [DÉFAUT 0,31 mm/px]
    mm_par_px: float = 0.31
    #: Répétabilité de pose avant/après (EXG-PHY-048). [DÉFAUT 50 mm]
    ecart_position_max_mm: float = 50.0
    #: Répétabilité de lacet avant/après (EXG-PHY-048). [DÉFAUT 1,5°]
    ecart_lacet_max_deg: float = 1.5

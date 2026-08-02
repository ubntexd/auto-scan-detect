"""Configuration du contrôle qualité — TOUS les seuils vivent ici (§24.1).

Aucun seuil n'est codé en dur ailleurs dans le module. Les valeurs par
défaut marquées [DÉFAUT] viennent du tableau §24.1 du CDC ; les autres
sont provisoires et seront recalées en TP-03/TP-04 (cf. QUESTIONS.md).

Les seuils d'intensité (`seuil_saturation`, `seuil_noir`) sont exprimés
dans l'échelle native de l'image (0–255 pour uint8). Les mesures de flou
et de dérive sont calculées sur l'image normalisée dans [0, 1] par la
dynamique du dtype.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class QcConfig:
    #: Flou (variance du laplacien normalisée) : en dessous → INVALIDE.
    seuil_flou_invalide: float = 5e-4
    #: Zone grise du flou : entre `seuil_flou_invalide` (inclus) et cette
    #: valeur (exclue) → ACCEPTABLE_AVEC_RESERVE. Au-dessus → VALIDE.
    seuil_flou_reserve: float = 2e-3
    #: Un pixel est saturé si sa valeur >= ce seuil (échelle native).
    seuil_saturation: float = 250.0
    #: % de pixels saturés strictement au-dessus duquel la vue est INVALIDE. [DÉFAUT 2 %]
    pct_surexposition_max: float = 2.0
    #: Un pixel est noir si sa valeur <= ce seuil (échelle native).
    seuil_noir: float = 5.0
    #: % de pixels noirs strictement au-dessus duquel la vue est INVALIDE. [DÉFAUT 5 %]
    pct_sousexposition_max: float = 5.0
    #: ISO au-delà duquel la vue est ACCEPTABLE_AVEC_RESERVE (EXG-PHY-021). [DÉFAUT 400]
    iso_max: int = 400
    #: Dérive moyenne vs image de référence (en % de la dynamique) strictement
    #: au-dessus de laquelle la vue est A_REPRENDRE (optique masquée/souillée). [DÉFAUT 5 %]
    derive_reference_max_pct: float = 5.0

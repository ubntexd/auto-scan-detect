# MISSION — registration
> Fiche du gardien. v1.0 — vague 3. Plafond 3 tours. NIVEAU 1 (conditionne le verdict comparatif).

## 1. Objet
**Recalage avant/après** (§28) : numpy pur.
```python
recaler(points_avant: ndarray[N,2], points_apres: ndarray[N,2], config) -> ResultatRecalage
comparer_zones(zones_avant, zones_apres, transformation) -> AppariementZones
verifier_repetabilite(pose_avant, pose_apres, config) -> bool   # EXG-PHY-048
```
`ResultatRecalage` : transformation (similitude 2D : échelle, rotation,
translation), score ∈ [0,1] (EXG-IA-032, fonction décroissante du résidu
RMS normalisé), residu_rms_px, comparable: bool (score ≥ config.seuil →
sinon NON_COMPARABLE, EXG-IA-033), n_points_utilises.

## 2. Règles
- Estimation par moindres carrés avec écrêtage des aberrants (config.
  fraction_aberrants) ; JAMAIS de revendication pixel-parfait : le résidu
  est TOUJOURS exposé (EXG-IA-031, documenté).
- Dégénéré (N < config.n_points_min, points colinéaires, résidu explosif)
  → comparable=False, motif explicite, AUCUNE exception.
- comparer_zones : appariement au niveau ZONE (centres transformés,
  distance < config.seuil_appariement_mm) — jamais pixel (EXG-IA-034).
- verifier_repetabilite : |Δx|,|Δy| ≤ 50 mm et |Δlacet| ≤ 1,5° (config,
  défauts EXG-PHY-048).

## 3. EXG assignées
EXG-IA-030, -031, -032, -033, -034, EXG-PHY-048, EXG-PHY-049 (score
journalisable dans le résultat). (7)

## 4. Oracle (synthétique, seedé, aucun binaire)
Transformation connue (échelle 1,02, rotation 1,2°, translation 30;−12 px)
appliquée à 40 points + bruit σ∈{0, 0,5, 2 px} → retrouvée (échelle ±1 %,
rotation ±0,1°, translation ±1 px à bruit nul) ; 20 % d'aberrants injectés
→ toujours retrouvée ; 3 points colinéaires → NON_COMPARABLE sans crash ;
score strictement décroissant avec le bruit ; zones : appariement exact
sur cas construit, zone orpheline détectée ; répétabilité : cas aux bornes
(50 mm exact = conforme, 50,1 = non).

## 5. Interdits / 6. Acceptation
Standard. numpy seul. pytest < 60 s, 7/7 EXG, mutation ≥ 85 %.

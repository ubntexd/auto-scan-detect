# Interface `LightingController` — v1.0.0

## Méthodes

| Méthode | Entrée | Sortie | Sémantique d'erreur |
|---|---|---|---|
| `set_pattern(p)` | `Pattern` {modalite, orientation?, index_phase?, periode_mm?} | `PatternConfirmed` {horodatage} | `PatternFault` si un panneau est en défaut |
| `status()` | — | état des panneaux, compteurs d'heures, autodiagnostic (EXG-ECL-007) | — |

## Règles

- **Aucune acquisition en boucle ouverte** : `set_pattern` ne rend
  `PatternConfirmed` qu'après confirmation matérielle de l'état effectif
  du motif (EXG-DEV-022, EXG-ECL-004). Commutation ≤ 50 ms (EXG-ECL-003).
- Le fake DOIT pouvoir injecter : latence de commutation, échec de
  confirmation, panneau défaillant (→ modalités indisponibles, §25).

# Interface `SiteIO` — v1.0.0

Capteurs, barrière, afficheur, feu (EXG-CAP-*). Les capteurs de scan ne
sont PAS des dispositifs de sécurité (EXG-CAP-010) ; l'arrêt d'urgence est
câblé, hors logiciel (EXG-SEC-002) — cette interface ne fait que REMONTER
son état, jamais le commander.

## Événements remontés (flux)

`vehicle_approaching`, `vehicle_in_zone`, `vehicle_stopped` {x_mm},
`vehicle_left`, `second_vehicle_detected`, `person_in_zone`,
`ambient_light` {lux, contribution_pct}, `emergency_stop_active`,
`barrier_fault`.

## Commandes

| Méthode | Note |
|---|---|
| `display(message)` | messages EXG-CAP-015 ; jamais couleur seule (EXG-CAP-016) |
| `barrier_request(open\|close)` | transite par l'automate, jamais direct (EXG-CAP-021) |
| `beep()` | EXG-CAP-017 |

## Règles

- Le fake est **scriptable** : un scénario temporel (« véhicule arrive à
  t=0, s'arrête à t=4 s à x=+60 mm, repart à t=12 s ») se rejoue à
  l'identique. Tous les cas §50.6 doivent être scriptables.

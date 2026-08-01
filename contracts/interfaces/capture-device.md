# Interface `CaptureDevice` — v1.0.0

Abstraction stricte du dispositif de capture (EXG-GEN-013). Deux
implémentations obligatoires : `AdbCaptureDevice` (réelle) et
`FakeCaptureDevice` (rejoue un dossier d'images depuis disque).
**La même suite de tests de contrat tourne contre les deux.**

## Méthodes

| Méthode | Entrée | Sortie | Sémantique d'erreur |
|---|---|---|---|
| `arm()` | — | `Ready` | `DeviceUnavailable` si le terminal ne répond pas en 5 s (EXG-INF-015) |
| `shoot(order)` | `CaptureOrder` {module, modalite, index_phase, ordre_sequence_id, exposition} | `ShootAck` {horodatage, latence_ms} | `CaptureRefused` si non armé ; latence > 500 ms → alerte (EXG-DEV-024) |
| `pull(image_id)` | id | flux fichier + sha256 terminal | reprise sur interruption (EXG-DEV-054) ; le fichier n'est supprimé du terminal qu'après confirmation d'intégrité serveur (EXG-INF-018) |
| `telemetry()` | — | objet `telemetry.schema.json` | — |

## Règles

- Aucun paramètre automatique : l'exposition reçue est appliquée telle
  quelle, verrouillée (EXG-PHY-022). OIS OFF vérifié à l'armement (EXG-DEV-002).
- Le fake DOIT pouvoir injecter : latence configurable, échec de `pull`,
  fichier corrompu (sha divergent), terminal en surchauffe.

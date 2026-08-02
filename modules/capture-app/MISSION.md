# MISSION — capture-app — STATUT : BLOQUÉE (TP-01)
> Gardien, v1.0. Ce module est l'application Android (Kotlin, Camera2).
> Il ne peut être NI développé NI testé sans : (1) succès de TP-01 sur le
> CAMON 50 Pro 5G réel (EXG-DEV-007 — bloquant absolu), (2) une chaîne de
> build Android (non disponible dans l'environnement cloud actuel).
## Ce qui existe déjà et le contraint
- contracts/interfaces/capture-device.md : le protocole qu'elle devra
  parler côté serveur (implémenté et testé par device-gateway).
- Le fake device-gateway définit le comportement attendu : reprise de
  flux, sha terminal, télémétrie telemetry.schema.json, kiosque
  (EXG-DEV-050..058).
## À produire quand TP-01 sera fait
Application Kotlin : Camera2 manuel intégral (EXG-DEV-051), préarmement
(052), séquencement conditionné aux confirmations (053), empreintes +
reprise (054), télémétrie (055), redémarrage auto (056), kiosque (057),
tampon 48 h (058). La suite de contrat de device-gateway (fixture factory)
devra passer contre l'implémentation ADB réelle.
## Décision de non-développement tracée le 02/08/2026 par le gardien.

# Limites du modèle optique simplifié du générateur synthétique.
#
# Le banc physique n'existe pas encore (MISSION §4). Ces questions remontent
# au gardien des contrats si le modèle s'avère insuffisant pour caler TP-02/TP-04.

## Modèle actuel

- Réflexion spéculaire paraxiale : Δu ≈ 2 · L_panneau · s.
- Phase observée φ = (4π · L / p) · s — pas de porteuse géométrique de
  perspective, pas de distorsion optique, albedo et modulation uniformes.
- `distance_camera_surface_mm` est porté par la config (contrat) mais n'entre
  pas dans la sensibilité phase→pente du modèle simplifié (seul L_panneau
  intervient). À revisiter quand le modèle stéréo caméra/panneau sera figé.

## Questions ouvertes

1. Faut-il intégrer un terme de sensibilité dépendant de
   `distance_camera_surface_mm` (géométrie caméra–surface–panneau complète)
   avant TP-02, ou le facteur 2L/p suffit-il pour la qualification?
2. La définition opérationnelle du « diamètre » d'une bosse gaussienne
   (ici 4σ) doit-elle être alignée sur le FWHM (≈ 2,355 σ) de la table §10?
3. Le seuil de modulation provisoire (défaut 0,05 sur intensités [0,1])
   sera calé en TP-02/TP-04 — confirmer l'unité (absolu vs. relatif à A).

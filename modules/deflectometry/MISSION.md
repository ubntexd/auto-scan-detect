# MISSION — deflectometry

> Fiche de mission rédigée par le chef de projet (gardien des contrats).
> Version 1.0 — vague 1. Plafond : **3 tours de PR** ; au 4ᵉ rejet la PR est
> parquée et le problème remonte comme question de spécification.

## 1. Objet

Implémenter la **chaîne de reconstruction déflectométrique** (§16.5,
étape 9 du pipeline §26.1) comme une bibliothèque **pure sur tableaux
numpy** : 8 images de phase en entrée → carte de phase → carte de pente →
carte de courbure → détection de bosses sur la courbure, avec carte de
qualité. Aucune capture, aucun pilotage d'éclairage, aucune E/S : des
tableaux entrent, des tableaux sortent.

```python
reconstruct(images: ndarray[8, H, W], config: DeflectoConfig) -> DeflectoResult
# DeflectoResult: phase_h, phase_v, pente_x, pente_y, courbure,
#                 qualite (masque {EXPLOITABLE, NON_EXPLOITABLE}), modulation

detect_bumps(courbure: ndarray, qualite: ndarray, config) -> list[BumpZone]
# BumpZone: bbox_px, profondeur_estimee_mm, diametre_estime_mm, score
```

Ordre des 8 images (contrat, aligné §21.1) : H phases 0..3 (décalées de
π/2), puis V phases 0..3. Entrée nominale binnée 4096 × 3072 (EXG-CYC-013).

## 2. Contrat

- Types de `contracts/` uniquement pour tout ce qui en relève
  (`Modalite.STRUCTUREE_H/V`, `index_phase` 0–3 de `image.schema.json`).
- `DeflectoConfig` porte la géométrie nécessaire à la conversion px → mm :
  `gsd_mm_px`, `periode_motif_mm` (≤ 40, EXG-ECL-020), distances
  panneau/surface/caméra. Toute valeur géométrique vient de la config —
  aucune constante magique dans le code.
- Le traitement suit EXG-ECL-023 : détection sur la **carte de courbure**,
  jamais sur l'image brute.
- La détection ne s'applique qu'aux pixels `EXPLOITABLE` ; les zones de
  saturation, d'ombre ou d'absence de réflexion du panneau sont marquées
  `NON_EXPLOITABLE` via l'**amplitude de modulation** (EXG-ECL-026).
  Le seuil de modulation est un paramètre de config (défaut provisoire,
  sera calé en TP-02/TP-04).

## 3. Exigences assignées (chacune → au moins un test marqué)

| Exigence | Attendu dans ce module |
|---|---|
| `EXG-ECL-021` | Reconstruction de phase par décalage 4 phases (algorithme 4-buckets), testée sur signal synthétique connu |
| `EXG-ECL-022` | Les deux orientations H et V sont traitées et combinées |
| `EXG-ECL-023` | Chaîne phase → pente → courbure ; `detect_bumps` ne lit QUE la courbure et la qualité |
| `EXG-ECL-025` | Sensibilité : bosse synthétique 20 mm / 0,3 mm détectée (voir oracle) |
| `EXG-ECL-026` | Carte de qualité produite ; zones saturées/sombres → `NON_EXPLOITABLE`, exclues de la détection |
| `EXG-CYC-013` | Fonctionne à la résolution binnée 4096 × 3072 dans le budget mémoire d'un worker (< 2 Go par appel) |
| `EXG-IA-017` | La sortie expose `confirmee_par_deflectometrie: bool` — seul ce module peut confirmer une bosse |
| `EXG-GEN-010` | Chaque `BumpZone` porte un `score` ∈ [0, 1] |

## 4. Oracle — comment tu sais que tu as fini

Le banc physique n'existe pas encore : **ton oracle est la simulation
numérique**, et elle fait partie de tes tests.

1. **Générateur synthétique** (dans `tests/synth.py`, déterministe, seedé,
   AUCUN binaire commité) : à partir d'une surface analytique z(x, y), il
   produit les 8 images de phase que verrait la caméra face au panneau
   (modèle réflexion spéculaire simplifié documenté dans le code).
2. **Cas nominal** : surface plane + bosse gaussienne (profondeur 0,3 mm,
   diamètre 20 mm) → `detect_bumps` rend exactement 1 zone, position à
   ± 5 px, profondeur estimée à ± 30 %.
3. **Cas nul** : surface strictement plane → **zéro détection** (avec bruit
   gaussien d'amplitude paramétrée, à 3 niveaux de bruit).
4. **Cas limite** : bosse 10 mm / 0,15 mm (sous seuil table §10) → absence
   de détection OU score < 0,5 — jamais une détection confiante.
5. **Cas qualité** : région saturée injectée → marquée `NON_EXPLOITABLE`,
   aucune bosse détectée dedans, les bosses HORS de la région restent
   détectées.
6. **Invariance** : la même bosse déplacée en 4 positions du champ donne
   4 détections cohérentes (pas d'effet de bord non documenté).

## 5. Technique

- Python 3.12, **numpy uniquement** en production (scipy autorisé si
  indispensable, à justifier dans la PR). pytest en dev.
- Arborescence : `modules/deflectometry/src/deflectometry/`,
  `modules/deflectometry/tests/`, `modules/deflectometry/pyproject.toml`.
- Performance : `reconstruct` + `detect_bumps` < 10 s sur 4096 × 3072 en
  CI GitHub (pas de GPU — vectorisation numpy pure).
- Marqueurs : `@pytest.mark.exigence("EXG-ECL-021")` etc., déclarés dans
  `pyproject.toml`.

## 6. Interdits

- Aucune modification hors de `modules/deflectometry/`.
- Aucun import d'un autre module ; `contracts/` en lecture seule.
- Aucune E/S fichier en production ; les tests génèrent leurs données,
  aucune image binaire dans le dépôt.
- Pas de deep learning ici : cette chaîne est du traitement du signal
  déterministe. La partie apprise vit ailleurs (`detect-fuse`).
- Si le modèle optique simplifié du générateur te semble insuffisant,
  documente la limite dans `QUESTIONS.md` au lieu de complexifier seul.

## 7. Acceptation (mécanique)

N0 vert < 60 s · 8/8 exigences couvertes par un test marqué · les 6 cas de
l'oracle passent · score de mutation ≥ 85 % · 2 tours d'audit consécutifs à
vide · contrat inchangé.

## 8. Livraison

Branche `module/deflectometry`, PR vers `main`, titre
`feat(deflectometry): reconstruction phase→courbure + détection (vague 1)`.
Description : exigences couvertes, hypothèses du modèle optique du
générateur, toute déviation. Tests verts localement AVANT le push.

# QUESTIONS / limites documentées — registration (vague 3)

Choix d'interprétation à trancher côté spécification (TP-03/TP-04) :

1. **Normalisation du résidu pour le score (EXG-IA-032).** La MISSION
   impose un score « fonction décroissante du résidu RMS normalisé »
   sans définir la normalisation. Choix v1 :
   `score = 1 / (1 + residu_rms_px / residu_reference_px)` avec
   `residu_reference_px = 5.0` (provisoire). Strictement décroissant,
   1 à résidu nul, borné dans [0, 1]. À recaler sur données TP.

2. **Seuil de score `seuil_score = 0.5` provisoire.** Le CDC parle d'un
   « seuil » (EXG-IA-033) sans valeur [DÉFAUT]. À caler en TP-04 avec la
   normalisation ci-dessus (0,5 ⇔ résidu RMS = 5 px ≈ 1,6 mm au GSD
   balayage).

3. **Signature de `comparer_zones` — DÉCIDÉ (arbitrage gardien, tour
   2).** La MISSION donne 3 arguments mais référence
   `config.seuil_appariement_mm` : la config est ajoutée en 4ᵉ paramètre
   **obligatoire, sans valeur par défaut** — la config versionnée est
   toujours passée explicitement, aucun seuil par défaut silencieux
   (cohérent avec le reste du projet). Verrouillé par test.

4. **Unité des centres de zones — DÉCIDÉ (même arbitrage).** Centres
   exprimés en pixels (repère image), distance d'appariement convertie
   en mm via `mm_par_px` de la config explicite (défaut de champ
   0,31 mm/px, GSD balayage CDC §10). Si les zones amont arrivent déjà
   en mm dans R0, poser `mm_par_px = 1.0` dans la config versionnée.

5. **Entrées de recalage réduites aux points appariés.** EXG-IA-030
   cite pose, contours, points caractéristiques et segments ; la v1
   n'exploite que des points caractéristiques déjà appariés (l'amont —
   segmentation/detect-fuse — fournit les correspondances). Contours et
   segments viendront enrichir l'appariement en vague d'intégration.

6. **`residu_max_px = 20.0` (résidu explosif) provisoire.** Aucune
   valeur CDC ; l'oracle ne dépend pas de la valeur exacte (cas
   construit très au-delà).

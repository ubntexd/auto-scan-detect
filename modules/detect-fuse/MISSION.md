# MISSION — detect-fuse
> Fiche du gardien. v1.0 — vague 3. Plafond 3 tours. NIVEAU 1 (alimente verdict).

## 1. Objet
Règles de **fusion multimodale des détections** (§26.3) : module PUR, stdlib.
```python
fusionner(detections: tuple[Detection,...], config: FusionConfig) -> tuple[AnomalieFusionnee,...]
```
`Detection` (gelée) : classe (ClasseAnomalie du contrat), modalite (Modalite),
score ∈ [0,1] (validé, NaN→ValueError), face, bbox, gsd_mm_px,
dimension_estimee_mm, vue_ciblee: bool. `AnomalieFusionnee` : classe, statut
(StatutAnomalie), score_fusionne, modalites, motifs, dimension_estimee_mm.

## 2. Règles (ordre strict, config = source des seuils, AUCUN en dur)
1. Groupement : détections de même classe+face dont les bbox se recouvrent
   (IoU ≥ config.iou_groupe) fusionnent en une anomalie.
2. EXG-IA-015 : mono-modalité → score plafonné à config.plafond_mono.
3. EXG-IA-016 : corroboration multi-modalités → score = 1−∏(1−sᵢ),
   règle EXPLICITE documentée dans le code.
4. EXG-IA-017 : BOSSE sans modalité STRUCTUREE_* → statut LOW_CONFIDENCE
   d'office (jamais confirmable par diffuse seule).
5. EXG-IA-018 : RAYURE/ERAFLURE avec dimension < config.seuil_rayure_fine_mm
   ET aucune vue_ciblee → LOW_CONFIDENCE.
6. EXG-IA-022/PHY-050 : dimension_estimee < seuil de la table §10 pour sa
   classe (config.table_detectabilite: dict classe→mm) → LOW_CONFIDENCE.
7. EXG-IA-025 : score_fusionne < config.seuil_confiance → TO_REVIEW,
   sinon DETECTED. (LOW_CONFIDENCE des règles 4–6 prime sur DETECTED.)
8. Classes de rejet (REFLET/OMBRE/MARQUAGE_COMMERCIAL) : jamais dans la
   sortie anomalies ; retournées séparément (champ rejets) avec motif.

## 3. EXG assignées (test marqué chacune)
EXG-IA-015, -016, -017, -018, -022, -025, EXG-GEN-010 (score partout),
EXG-PHY-050. (8)

## 4. Oracle
Table ≥ 25 cas (chaque règle + priorités entre 4/5/6/7) ; propriétés seedées
(1000 entrées) : mono-modalité ⇒ score ≤ plafond ; BOSSE sans STRUCTUREE ⇒
jamais DETECTED ; sortie déterministe, triée par score décroissant ; 2
configs différentes prouvent qu'aucun seuil n'est en dur.

## 5. Interdits / 6. Acceptation
Standard (rien hors module, pureté, contracts RO). pytest < 30 s, 8/8 EXG,
mutation ≥ 90 %.

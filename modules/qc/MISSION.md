# MISSION — qc

> Fiche du gardien des contrats. Version 1.0 — vague 2. Plafond 3 tours.

## 1. Objet

Implémenter le **contrôle qualité des images** (§24 du CDC) : fonctions
pures sur tableaux numpy + métadonnées, exécutées AVANT toute analyse IA
(EXG-QLT-001 / EXG-GEN-007 — donc AUCUNE dépendance vers un module de
détection). Python 3.12, numpy uniquement en production.

```python
controler_vue(image: ndarray | None, meta: MetaVue, config: QcConfig) -> ResultatQc
controler_sequence(attendues: Sequence[str], recues: Sequence[str]) -> ResultatSequence
statut_dossier(resultats: Sequence[ResultatQc], vues_obligatoires: Sequence[str]) -> StatutDossier
```

`ResultatQc` : statut (enum StatutVue du contrat, valeurs EXACTES),
controles: dict {nom_controle: valeur_mesuree} (EXG-QLT-012 — chaque
contrôle exécuté laisse sa mesure, même quand il passe).

## 2. Contrôles à implémenter (v1 logicielle du tableau §24.1)

| Contrôle | Méthode | Effet |
|---|---|---|
| Flou de mise au point | variance du laplacien normalisée | < seuil → INVALIDE ; zone grise → ACCEPTABLE_AVEC_RESERVE |
| Surexposition | % pixels ≥ seuil_saturation | > 2 % [DÉFAUT] → INVALIDE |
| Sous-exposition | % pixels ≤ seuil_noir | > 5 % [DÉFAUT] → INVALIDE |
| ISO hors plage | meta.iso > 400 | ACCEPTABLE_AVEC_RESERVE (EXG-PHY-021) |
| Fichier corrompu | meta.sha256_annonce ≠ sha256 recalculé, ou image=None | INVALIDE |
| Optique masquée/souillée | écart moyen vs image de référence fournie (meta.reference) | dérive > 5 % [DÉFAUT] → A_REPRENDRE |
| Vue manquante | controler_sequence | listée dans ResultatSequence.manquantes |
| Doublon / perte d'index | controler_sequence | listées ; aucune tolérance |

Tous les seuils vivent dans `QcConfig` avec les valeurs [DÉFAUT] ci-dessus
(elles seront recalées en TP-03/TP-04 — aucun seuil en dur dans le code).
Contrôles « gouttes sur protection » et « cadrage » : HORS v1 logicielle
(exigent segmentation/banc) — documente-le dans QUESTIONS.md.

Règle de combinaison : le statut final d'une vue est le PIRE statut de ses
contrôles (ordre : VALIDE < ACCEPTABLE_AVEC_RESERVE < A_REPRENDRE < INVALIDE).
`statut_dossier` : une vue OBLIGATOIRE INVALIDE (ou manquante) → dossier
non complet, non certifiable (EXG-QLT-011).

## 3. Exigences assignées

EXG-QLT-001 (aucun import de détection — test d'introspection des imports),
EXG-QLT-010, EXG-QLT-011, EXG-QLT-012, EXG-GEN-007, EXG-PHY-021. (6)

## 4. Oracle

Images synthétiques générées dans les tests (seedées, aucun binaire) :
1. Damier net vs flous gaussiens croissants → la variance du laplacien
   décroît de façon MONOTONE et le statut se dégrade aux seuils.
2. Patch saturé de surface croissante → bascule INVALIDE exactement au
   seuil configuré (teste 2 configs différentes pour prouver qu'aucun
   seuil n'est en dur).
3. Image sombre ; image None ; sha corrompu (1 octet) → INVALIDE.
4. meta.iso=500 sur image parfaite → ACCEPTABLE_AVEC_RESERVE.
5. Séquence avec trou, avec doublon, complète → détections exactes.
6. Dossier : vue obligatoire INVALIDE → non certifiable ; la même vue non
   obligatoire → dossier complet.
7. Chaque ResultatQc contient les mesures de TOUS les contrôles exécutés.

## 5. Interdits

Rien hors modules/qc/ ; aucun import de module de détection ni d'aucun
autre module ; aucune E/S fichier en production (le sha est calculé sur
des bytes passés en paramètre) ; aucun seuil en dur.

## 6. Acceptation

pytest vert < 60 s · 6/6 EXG marquées · mutation ≥ 85 % ·
src/qc + tests + pyproject.toml (marqueur exigence).

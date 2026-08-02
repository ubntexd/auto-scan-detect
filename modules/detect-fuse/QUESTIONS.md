# QUESTIONS / limites documentées — detect-fuse (vague 3)

Choix d'interprétation pris pour la v1, à trancher côté gardien/contrat :

1. **Signature de `fusionner` vs champ `rejets` (règle 8).** La fiche donne
   `fusionner(...) -> tuple[AnomalieFusionnee, ...]` mais la règle 8 exige
   un « champ rejets » séparé. Retenu : `fusionner` retourne
   `ResultatFusion(anomalies, rejets)`, deux tuples d'`AnomalieFusionnee`
   triés par score décroissant. Si la sortie plate est exigée, l'appelant
   lit `resultat.anomalies`.

2. **Corroboration intra-modalité : max par modalité, pas de produit.**
   EXG-IA-016 donne `1 − ∏(1 − sᵢ)` sans préciser l'assiette. Retenu :
   `s_m = max` des scores de chaque modalité, produit sur les modalités
   DISTINCTES uniquement — deux détections de la même modalité (même
   source physique) ne se corroborent pas entre elles. Documenté dans
   `fusion._score_fusionne`.

3. **Dimension du groupe = max des estimations.** Pour les règles 5 et 6,
   la dimension de l'anomalie fusionnée est la plus grande
   `dimension_estimee_mm` du groupe (estimation la plus favorable à la
   détectabilité). Alternative possible : dimension de la vue au meilleur
   GSD.

4. **Classe absente de `table_detectabilite` → règle 6 non applicable.**
   La table §10 ne couvre pas toutes les classes (ex.
   DIFFERENCE_NON_CLASSEE, ZONE_NON_EXPLOITABLE). Une classe absente
   n'est pas contrainte par la règle 6 (pas de ValueError). L'exhaustivité
   de la table versionnée relève de l'orchestrateur.

5. **Rejets : groupés et scorés, statut REJECTED, règles 4–7 non
   appliquées.** Les détections REFLET/OMBRE/MARQUAGE_COMMERCIAL sont
   groupées (règle 1) et scorées (règles 2–3) pour la traçabilité, avec
   motif EXG-IA-020, statut toujours `REJECTED`. Elles ne corroborent
   jamais une anomalie (retirées AVANT la fusion) et les statuts 4–7 ne
   leur sont pas appliqués.

6. **CONTEXTE non corroborant — DÉCIDÉ (arbitrage gardien, tour 2).**
   La modalité CONTEXTE (ultra grand-angle, GSD ≈ 1,45 mm/px, valeur
   probante faible — le CDC la réserve à la vue d'ambiance) NE CORROBORE
   PAS : une détection CONTEXTE peut exister dans la sortie et être
   listée dans `modalites`, mais elle ne compte ni pour lever le plafond
   mono (EXG-IA-015) ni dans le produit 1 − ∏(1 − sᵢ) (EXG-IA-016).
   Exemple : RAYURE vue en RASANTE_GAUCHE + CONTEXTE = mono-modalité
   plafonnée. Implémenté dans `fusion._score_fusionne`, prouvé par les
   cas `q6-*` de la table.

7. **`FusionConfig` sans valeurs par défaut.** Aucun seuil n'a de défaut :
   l'appelant fournit tout explicitement (prouvé par l'oracle à deux
   configurations). Le jeu nominal issu de §10/TP-04 devra être versionné
   côté contrats/orchestrateur, pas dans ce module.

8. **Seuil de rayure fine appliqué aussi à ERAFLURE.** La fiche (règle 5)
   cite « RAYURE/ERAFLURE » alors qu'EXG-IA-018 ne parle que de rayure
   fine ; la fiche prime : les deux classes passent par
   `seuil_rayure_fine_mm`.

9. **Bbox d'aire nulle refusée par contrat (constat auditeur 7).** Une
   `Bbox` dégénérée (largeur ou hauteur ≤ 0, coordonnées non finies ou
   inversées) lève `ValueError` à la construction — une détection sans
   étendue spatiale n'est pas une détection valide, et l'IoU resterait
   indéfini. Vérifié par `test_bbox_degeneree_leve_valueerror`.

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

6. **CONTEXTE compte comme modalité corroborante.** Rien dans §26.3
   n'exclut la modalité CONTEXTE de la corroboration ; elle est traitée
   comme les autres (hors confirmation BOSSE, réservée à STRUCTUREE_*).
   À restreindre si le gardien en décide autrement.

7. **`FusionConfig` sans valeurs par défaut.** Aucun seuil n'a de défaut :
   l'appelant fournit tout explicitement (prouvé par l'oracle à deux
   configurations). Le jeu nominal issu de §10/TP-04 devra être versionné
   côté contrats/orchestrateur, pas dans ce module.

8. **Seuil de rayure fine appliqué aussi à ERAFLURE.** La fiche (règle 5)
   cite « RAYURE/ERAFLURE » alors qu'EXG-IA-018 ne parle que de rayure
   fine ; la fiche prime : les deux classes passent par
   `seuil_rayure_fine_mm`.

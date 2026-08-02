# QUESTIONS / limites documentées — qc (vague 2)

Points hors périmètre v1 ou choix d'interprétation à trancher côté
spécification (TP-03/TP-04) :

1. **Contrôle « gouttes sur protection » : HORS v1 logicielle.** Sa
   détection exige une segmentation des gouttelettes sur la vitre de
   protection (ou un capteur dédié) — donc une dépendance à un module de
   détection, interdite par EXG-QLT-001/EXG-GEN-007, ou un banc physique.
   À spécifier en vague d'intégration (probablement via l'écart à l'image
   de référence, une fois le banc TP-03 disponible pour caler un seuil).

2. **Contrôle « cadrage » : HORS v1 logicielle.** Vérifier que le véhicule
   est correctement cadré demande une segmentation véhicule/fond (module
   de détection) ou les données de position du portique (POSITION_CHECK,
   module orchestrateur). La v1 du QC est purement image+méta ; le cadrage
   sera couvert par l'automate portique ou par une v2 avec entrée dédiée.

3. **Seuils de flou provisoires.** `seuil_flou_invalide = 5e-4` et
   `seuil_flou_reserve = 2e-3` (variance du laplacien 4-connexe de l'image
   normalisée [0, 1]) sont des défauts d'attente : le CDC §24.1 ne donne
   pas de valeur [DÉFAUT] pour le flou. À recaler en TP-03/TP-04 sur
   images réelles. L'oracle ne dépend d'aucune de ces valeurs (il choisit
   ses seuils entre des mesures relevées).

4. **« Variance du laplacien normalisée » — convention retenue.** L'image
   est normalisée dans [0, 1] par la dynamique de son dtype (255 pour
   uint8) AVANT le laplacien ; la mesure est donc indépendante du dtype
   mais PAS du contraste de la scène. Une normalisation par le contraste
   local (mesure invariante à l'éclairement) est une alternative à
   trancher au calage TP-03.

5. **« Écart moyen vs référence » — convention retenue.** Dérive =
   moyenne de |image − référence| sur images normalisées [0, 1], exprimée
   en % de la dynamique (`> 5 %` [DÉFAUT] → A_REPRENDRE). Alternative
   possible : écart relatif à la moyenne de la référence. À confirmer
   avec la procédure d'acquisition de l'image de référence (optique
   propre, éclairage contrôlé) en TP-03.

6. **« Perte d'index » — interprétation.** `controler_sequence` classe
   toute vue reçue absente de la liste attendue dans `inattendues`
   (perte/corruption d'index de vue) et toute vue attendue absente dans
   `manquantes`. Si la « perte d'index » désigne plutôt un trou dans une
   numérotation continue de trames, il faudra une entrée supplémentaire
   (numéros d'index bruts) — à préciser.

7. **A_REPRENDRE sur vue obligatoire et certifiabilité.** EXG-QLT-011 ne
   traite explicitement que INVALIDE/manquante (→ non complet, non
   certifiable). Choix retenu : une vue obligatoire A_REPRENDRE laisse le
   dossier COMPLET mais NON CERTIFIABLE tant qu'elle n'est pas reprise
   (sémantique de « à reprendre »). À valider.

8. **Contrôle sha non exécutable ≠ échec.** Si `meta.sha256_annonce` ou
   `meta.donnees` manque (et image présente), le contrôle de corruption
   n'est pas exécuté (absent de `controles`). Si le contrat aval exige
   que l'absence de sha soit elle-même un défaut, le statut devra être
   durci — à trancher avec le module storage-integrity.

9. **Seuils d'intensité en échelle native.** `seuil_saturation = 250` et
   `seuil_noir = 5` sont exprimés dans l'échelle du capteur (uint8). Pour
   des images 10/12 bits, la config devra porter les valeurs adaptées
   (aucune conversion implicite n'est faite).

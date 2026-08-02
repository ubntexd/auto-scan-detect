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
   `manquantes`. La MULTIPLICITÉ est vérifiée (tour 2, C6) : une vue
   attendue n fois et reçue k < n fois produit n−k occurrences dans
   `manquantes` ; reçue plus de fois qu'attendue → `doublons`. Si la
   « perte d'index » désigne plutôt un trou dans une numérotation continue
   de trames, il faudra une entrée supplémentaire (numéros d'index bruts)
   — à préciser.

7. **A_REPRENDRE sur vue obligatoire et certifiabilité.** EXG-QLT-011 ne
   traite explicitement que INVALIDE/manquante (→ non complet, non
   certifiable). Choix retenu : une vue obligatoire A_REPRENDRE laisse le
   dossier COMPLET mais NON CERTIFIABLE tant qu'elle n'est pas reprise
   (sémantique de « à reprendre »). À valider.

8. **Contrôle sha non exécutable ≠ échec — mais TRACÉ (durci au tour 2).**
   Si `meta.sha256_annonce` ou `meta.donnees` manque (et image présente et
   exploitable), le contrôle de corruption n'est pas bloquant mais laisse
   la trace `controles["fichier_corrompu"] = "sha_non_verifiable"`. Si le
   contrat aval exige que l'absence de sha soit elle-même un défaut, le
   statut devra être durci — à trancher avec le module storage-integrity.

9. **Seuils d'intensité en échelle native — interaction float (C5).**
   `seuil_saturation = 250` et `seuil_noir = 5` sont exprimés dans
   l'échelle du capteur (uint8). Pour des images 10/12 bits OU des images
   float déjà normalisées [0, 1], la config DOIT porter des valeurs
   cohérentes avec l'échelle réellement utilisée (aucune conversion
   implicite n'est faite : une image float [0, 1] avec les seuils uint8
   par défaut serait vue 100 % sous-exposée). À verrouiller avec le
   contrat image (dtype/échelle) du module capture.

10. **Contrat d'erreur de `controler_vue` (tour 2, arbitrage gardien).**
    Une entrée qui viole le contrat d'appel amont lève `ValueError`
    (ce n'est PAS une mauvaise image, donc pas un statut) :
    - image non-2D (1D, 3D, …) → `ValueError` ;
    - `meta.reference` de forme différente de l'image → `ValueError`
      (le broadcasting numpy silencieux est interdit — couvre C4).
    En revanche une image 2D de forme dégénérée (vide, h < 3 ou w < 3,
    le laplacien exigeant 3×3) est une MAUVAISE image → statut INVALIDE
    avec la mesure `"IMAGE_DEGENEREE"`. Garde défensive complémentaire :
    aucune mesure NaN ne peut produire un statut — tout NaN force
    INVALIDE.

11. **Image uniforme → INVALIDE flou (C3, faux positif assumé).** Une
    image parfaitement uniforme (mur de couleur plein cadre, obturateur
    resté fermé sur zone médiane…) a une variance du laplacien nulle et
    est donc classée INVALIDE par le contrôle de flou alors qu'elle n'est
    pas « floue » au sens optique. Choix assumé : une vue sans aucun
    contenu structurel est inexploitable opérationnellement pour
    l'inspection. Un contrôle de contraste séparé (écart-type global) est
    à envisager au calage TP-03 pour distinguer « floue » de « sans
    contenu » dans les mesures.

12. **Sensibilité à la casse du sha (C7).** La comparaison
    `sha256_annonce` vs sha recalculé est une égalité de chaînes STRICTE,
    sensible à la casse. `hashlib.hexdigest()` produit des minuscules :
    le format contractuel de `sha256_annonce` est donc `^[a-f0-9]{64}$`
    (une annonce en majuscules serait comptée corrompue). À inscrire dans
    le schéma image du contrat si ce n'est pas déjà le cas.

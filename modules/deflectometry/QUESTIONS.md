# QUESTIONS / limites documentées — deflectometry (vague 1)

Limites du modèle optique simplifié du générateur (`tests/synth.py`) et de
la reconstruction, à trancher côté spécification ou à caler sur banc :

1. **Porteuse supposée connue.** La reconstruction retire une porteuse
   linéaire dérivée de la config (`2·pi·gsd/periode_motif`), cohérente avec
   le modèle caméra quasi-télécentrique à incidence normale du générateur.
   Sur banc réel, la porteuse dépendra de la géométrie exacte
   panneau/surface/caméra : elle devra venir d'un étalonnage sur plan de
   référence (à prévoir en TP-02). L'API `DeflectoConfig` pourra alors
   recevoir une carte de porteuse au lieu d'un scalaire.

2. **Plage de pente mesurable bornée.** La phase étant proportionnelle à la
   pente, la mesure exige `|d(phi)| < pi` par pixel, soit une variation de
   pente entre pixels voisins < `T/(4·d·gsd)` par pixel. Au-delà (défauts
   très raides ou géométrie trop sensible), la courbure locale se replie.
   La géométrie de test (`T = 20 mm`, `d = 50 mm`, `gsd = 0,5 mm/px`) a été
   choisie pour couvrir les bosses de la table §10 sans repliement. La
   géométrie réelle du portique devra être vérifiée contre ce critère.

3. **Modèle spéculaire au premier ordre.** Hypothèses : petites pentes
   (décalage panneau `2·d·s`), caméra télécentrique (pas de perspective ni
   distorsion), réflectance uniforme, parallaxe de hauteur négligée
   (`z << d`). Suffisant pour l'oracle numérique ; la validation
   métrologique complète relève du banc physique (TP-04).

4. **Cartes de pente et zones NON_EXPLOITABLE.** Le dépliement de phase
   (cartes `pente_x`/`pente_y` uniquement) est un dépliement 1D + alignement
   de lignes : une région NON_EXPLOITABLE traversant une ligne peut décaler
   la pente en aval de multiples de 2·pi. La détection n'est PAS affectée
   (elle ne lit que la courbure, calculée par différences locales repliées).

5. **Seuils provisoires.** `seuil_modulation = 0,05`, `seuil_saturation =
   0,98`, `profondeur_min_mm = 0,2`, `diametre_min_mm = 15` sont des défauts
   provisoires à caler en TP-02/TP-04 (la table §10 du CDC fixe seulement
   la bosse 20 mm/0,3 mm comme détectable et 10 mm/0,15 mm comme sous
   seuil).

6. **Signe du défaut (`est_creux`, tour 2).** `BumpZone.est_creux` expose
   le signe du défaut : True = enfoncement (laplacien positif au pic),
   False = protubérance vers la caméra. `profondeur_estimee_mm` reste
   toujours >= 0. Attention : le SIGNE physique dépend de la convention
   d'axes panneau/caméra (le lancer de rayons exact donne un décalage
   -2·d·s avec certaines conventions, cf. audit A8c) — l'amplitude et la
   détection n'en dépendent pas, mais l'orientation réelle du signe devra
   être confirmée à l'étalonnage TP-02 avant tout usage aval de ce champ.

7. **Estimation de profondeur calibrée sur profil gaussien.** L'estimateur
   (intégrale du laplacien sur le lobe central, identité `-4·pi·h/e`)
   suppose un défaut à profil approximativement gaussien. Pour des formes
   très différentes (arêtes, plis), la profondeur reste un ordre de
   grandeur ; la spéc ne demande ±30 % que sur la bosse gaussienne.

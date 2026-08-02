# QUESTIONS — portique-sim (banc N3, vague 3)

Frictions d'API rencontrées en ASSEMBLANT les 7 modules acceptés. Aucun
voisin n'a été modifié ; tout est contourné côté banc, documenté ici.
Aucun scénario n'a dû passer en xfail : S1–S7 aboutissent tous.

## Q1 — Énumérations dupliquées entre modules (conversion par valeur)
`FaceVehicule`, `ClasseAnomalie`, `StatutAnomalie`, `PolitiqueDefaillance`
existent en TROIS exemplaires indépendants (`detect_fuse.enums`,
`verdict.enums`, `orchestrator.enums` pour la politique). Les valeurs sont
identiques (même contrat) mais les types sont incompatibles :
l'assembleur doit convertir par valeur (`vd.FaceVehicule(face.value)`) à
chaque frontière detect_fuse → verdict et orchestrator → verdict.
**Contournement** : conversions explicites dans `simulateur.py`
(`_produire_verdict`, `_faces_depuis_recalage`). **Question** : un paquet
`contracts-enums` partagé est-il prévu, ou la conversion par valeur est-elle
le contrat d'assemblage officiel ?

## Q2 — L'état RETRY du portique est une impasse de la matrice
`SWEEP_PROCESSING --qualite_insuffisante (essais < 2)--> RETRY` avec action
`ReprendreSequence`, mais AUCUNE ligne de la matrice ne part de RETRY (hors
arrêt d'urgence / maintenance) : impossible de rejouer réellement la
séquence après une reprise. **Contournement** : le banc modélise « reprises
épuisées » en passant `essais_qualite=2` (branche `essais ≥ 2 →
SCAN_COMPLETE` + `MarquerDossierIncomplet`), sans jamais entrer dans RETRY.
**Question au gardien orchestrator** : quelle transition sort de RETRY
(RETRY --reprise--> SCANNING_SWEEP ?) ?

## Q3 — Aucune transition de clôture pour un dossier avorté avant SCAN_AVANT
Si le véhicule repart pendant le scan AVANT (S5), le dossier est encore
OUVERT ; la matrice dossier n'offre aucune transition depuis OUVERT vers un
état clos (CLOS_INCOMPLET n'est atteignable que depuis WAITING_AFTER via
delai_depasse). Le dossier reste donc formellement OUVERT à jamais.
**Contournement** : le banc marque la trace `avorte=True` / `complet=False`
et produit un verdict ANALYSE_IMPOSSIBLE (EXG-GEN-011) sans transition
d'automate. **Question** : faut-il une ligne « OUVERT | vehicule_sorti |
CLOS_INCOMPLET » ?

## Q4 — VEHICULE_SORTI illisible depuis READY après SCAN_APRES
Après `SCAN_COMPLETE --scan_apres--> READY` (libération anticipée,
EXG-CYC-004), la sortie physique réelle du véhicule survient alors que le
portique est déjà READY — état sans ligne `vehicule_sorti`. Le banc doit
IGNORER l'événement site `VehicleLeft` dans ce cas (journalisé
`EVENEMENT_IGNORE`), sinon TransitionInterdite. Ce filtrage contextuel est
une responsabilité implicite de l'orchestrateur aval que la matrice ne
documente pas.

## Q5 — Le triage avant/après n'appartient à personne
`detect_fuse` produit DETECTED/TO_REVIEW/LOW_CONFIDENCE ; `verdict` exige
des statuts TRIÉS (PRE_EXISTING / POSSIBLE_NEW_DAMAGE / PERSISTENT_DIRT)
pour les règles 4–6, et re-classe tout DETECTED/CONFIRMED résiduel en
A_VERIFIER (règle 3). `registration.comparer_zones` fournit l'appariement
de zones mais aucun module ne pose les statuts comparatifs : c'est le banc
(orchestrateur aval, verdict Q8) qui implémente le triage
apparié→PERSISTENT_DIRT/PRE_EXISTING, orphelin-après→POSSIBLE_NEW_DAMAGE.
**Question** : ce triage doit-il être spécifié dans un module (detect-fuse ?
registration ?) plutôt que réinventé par chaque orchestrateur ?

## Q6 — BumpZone → Detection : conversion de bbox à la charge de l'appelant
`deflectometry.BumpZone.bbox_px` est en bornes INCLUSES (x_min..x_max),
`detect_fuse.Bbox` en borne max EXCLUE (+ exigence x_max > x_min strict).
L'assembleur doit faire `x_max + 1` et fournir lui-même classe/face/
modalité/`vue_ciblee` — aucune fabrique fournie. Contourné dans
`_analyser` ; signalé pour éviter les off-by-one chez d'autres intégrateurs.

## Q7 — `verifier_repetabilite` (registration) sans consommateur défini
L'API expose la répétabilité de pose (EXG-PHY-048) mais ni l'orchestrator
(gardes) ni verdict (EntreeVerdict) n'ont de champ pour la consommer. Le
banc ne l'utilise pas ; à raccorder quand un champ existera.

# QUESTIONS — orchestrator (vague 1)

Points de la matrice §20.2 dont la transcription exige une interprétation.
Conformément à la MISSION §6, les choix sont documentés ici au lieu d'être
décidés silencieusement ; chaque choix est réversible sans toucher au contrat.

## Q1 — `SCAN_COMPLETE | scan_apres → (dossier) AFTER_PROCESSING` : état portique ?

La ligne donne un état d'arrivée **du dossier** (`AFTER_PROCESSING` n'est pas
dans `EtatPortique`), sans préciser l'état d'arrivée du portique.
**Choix retenu** : côté dossier, `WAITING_AFTER --scan_apres--> AFTER_PROCESSING`
(action `LancerAnalyseIA`) ; côté portique, `SCAN_COMPLETE --scan_apres--> READY`
(actions `LancerAnalyseIA` + `LibererPortique`), l'analyse du scan après étant
asynchrone et portée par le dossier (EXG-CYC-004 : le portique doit pouvoir
traiter le véhicule suivant). Aucun événement « sortie après scan après »
n'existant dans la matrice, la libération est portée par cette transition.
**Question** : faut-il un état/événement intermédiaire (véhicule encore en zone) ?

## Q2 — `(dossier) WAITING_AFTER | retour_identifie → POSITIONING (portique)` : quel état portique de départ ?

La ligne fait partir une transition **portique** d'un état **dossier**.
**Choix retenu** : côté portique la reprise est reçue en `READY`
(`READY --retour_identifie [dossier avant trouvé]--> POSITIONING`, actions
`ReprendreScanApres` + `GuidageConducteur`) ; le dossier reste `WAITING_AFTER`
jusqu'à l'événement `scan_apres` (pas d'auto-transition parasite).
**Question** : le retour doit-il plutôt passer par `VEHICLE_APPROACH`
(détection d'approche normale puis association du dossier) ?

## Q3 — États `OUVERT` / `AVANT_EN_COURS` du dossier : transitions non listées

`EtatDossier` (contrat) contient `OUVERT` et `AVANT_EN_COURS`, mais la matrice
§20.2 ne donne aucune ligne les concernant explicitement.
**Choix retenu** (miroirs minimaux des lignes portique) :
`OUVERT --scan_avant--> AVANT_EN_COURS` (miroir de
`SCAN_COMPLETE --scan_avant--> BEFORE_PROCESSING`) et
`AVANT_EN_COURS --vehicule_sorti--> WAITING_AFTER` (miroir de
`WASH_AUTHORIZED --vehicule_sorti--> READY ; dossier → WAITING_AFTER`).
Tout autre événement sur ces états lève `TransitionInterdite`.

## Q4 — `WAITING_AFTER | delai_depasse → REPORT_READY | « dossier clos incomplet »`

La ligne cible `REPORT_READY` (« dossier complet et rapport disponible »)
avec l'action « dossier clos incomplet », alors que :
1. le contrat définit l'état dédié `CLOS_INCOMPLET` (`EtatDossier`), sinon
   inatteignable ;
2. EXG-CYC-031 interdit tout chemin produisant un état « complet » avec un
   pipeline incomplet.
**Choix retenu** : cible `CLOS_INCOMPLET` (actions `CloreDossierIncomplet` +
`MarquerDossierIncomplet`). C'est la seule déviation du texte littéral de la
matrice ; elle est imposée par la conjonction contrat + EXG-CYC-031.
**Question** : confirmer que `REPORT_READY` dans cette ligne est une coquille
du CDC (antérieure à l'ajout de `CLOS_INCOMPLET` au contrat ?).

## Q5 — `tout état | demande_maintenance` inclut-il `EMERGENCY_STOP` et `OFFLINE` ?

**DÉCIDÉ (gardien, audit tour 1 → corrections tour 2)** :
`demande_maintenance` est **INTERDITE** depuis `EMERGENCY_STOP` (le
réarmement acquitté DOIT précéder — EXG-SEC-004) et depuis `OFFLINE`
(système hors tension). « Tout état » = les 18 autres états. Implémenté
(`_SANS_MAINTENANCE` dans machine.py) et testé (transition interdite depuis
ces deux états + énumération exhaustive ajustée).

## Q6 — Gardes descriptives non bloquantes

Les gardes qui ne font que décrire l'événement (« tolérances EXG-PHY-040 »
pour `pose_conforme`, « EXG-PHY-044 » pour `stable`, « EXG-QLT-* » pour
`qualite_conforme`, « liste vide » pour `aucune_zone`, « sous-système …»
pour les trois issues d'autotest) sont considérées comme évaluées par
l'appelant AVANT le choix de l'événement : l'événement porte le résultat de
la garde. **Confirmé par arbitrage du gardien (audit tour 1)** : les champs
`tous_sous_systemes_nominaux` et `sous_systeme_critique_ko`, déclarés dans
`Gardes` mais jamais lus (gardes mortes), ont été **supprimés** au tour 2 —
les issues d'autotest sont entièrement portées par les événements
`autotest_ok` / `autotest_partiel` / `autotest_ko`. Les gardes réellement discriminantes (compteurs d'essais,
conditions EXG-CYC-020, politique, acquittement, délai, score de recalage,
cycle actif, unicité du véhicule, dossier trouvé) sont, elles, passées dans
`Gardes` et vérifiées ; une garde non satisfaite sans ligne alternative lève
`TransitionInterdite` (EXG-CYC-001).

## Q7 — Sorties de `REPOSITION`, `RETRY`, `DEGRADED`, `FAULT`, `MAINTENANCE`

La matrice §20.2 ne définit **aucune sortie nominale** pour ces états (seuls
`arret_urgence` et `demande_maintenance` s'y appliquent via « tout état »).
Choix retenu : ne rien inventer (MISSION §6 : ne pas « simplifier » ni
étendre la matrice) ; tout autre événement y lève `TransitionInterdite`.
**Exception décidée : voir SA-1 ci-dessous pour `DEGRADED`.**
**Question (reste ouverte pour la vague 2)** : quelles lignes de reprise
(ex. `REPOSITION --arret_detecte--> POSITION_CHECK`, `RETRY --reprise-->
SCANNING_SWEEP`, `FAULT --reparation--> SELF_TEST`, `MAINTENANCE
--fin_maintenance--> SELF_TEST`) seront ajoutées ?

## SA-1 — Amendement de spec : sortie de l'impasse `DEGRADED` (DÉCIDÉ)

**DÉCIDÉ (gardien, audit tour 1 → corrections tour 2)** : la transition
`DEGRADED --vehicule_sorti--> READY` (action `LibererPortique`) est ajoutée
à la matrice pour que les politiques `DEGRADED`/`BYPASS` soient exploitables
(après `BEFORE_PROCESSING --analyse_terminee [conditions non réunies]-->
DEGRADED`, le véhicule autorisé au lavage sort et le portique doit pouvoir
reprendre du service). **À refléter dans le CDC (§20.2) en vague 2.**

## Amendements de l'audit tour 2 (rappel)

- Validation de type de l'événement dans `step_portique`/`step_dossier`
  (`TypeError` contrôlé, symétrique à la validation d'état).
- `Gardes.horodatage` est **obligatoire** (plus de défaut epoch silencieux).
- Nouvelle garde `Gardes.dossier_complet` : en `COMPARING`, un dossier
  marqué incomplet produit `EmettreVerdictSuspendu(motif="DOSSIER_INCOMPLET")`
  même si le score de recalage est suffisant — jamais `EmettreVerdict`
  affirmatif (EXG-CYC-031, EXG-GEN-011).

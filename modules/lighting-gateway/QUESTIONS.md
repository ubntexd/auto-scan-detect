# QUESTIONS — lighting-gateway (vague 4)

Points de la MISSION et du contrat `lighting-controller.md` dont la
transcription exige une interprétation. Conformément à la pratique des
vagues précédentes, les choix sont documentés ici au lieu d'être
décidés silencieusement ; chacun est réversible sans toucher au
contrat.

## Q1 — Séquencement §21.1 : 13 confirmations, 11 commutations réelles

Le §21.1 compte **13 images** par terminal (3 diffuses en bracketing,
2 rasantes, 4 phases H, 4 phases V) et l'oracle exige « 13 commutations
confirmées dans l'ordre ». Or le bracketing −2/0/+2 EV de l'étape 1 est
une variation d'**exposition des terminaux**, pas d'éclairage : le
motif DIFFUSE est commuté **une fois** puis reste stable.

**Lecture retenue** : EXG-ECL-004 impose une confirmation avant CHAQUE
acquisition → la séquence pilotée est bien de **13 `set_pattern`
confirmés dans l'ordre**, dont les appels 2 et 3 sont des
**re-confirmations de stabilité** du motif DIFFUSE déjà affiché
(commutation à durée logique nulle, journalisée `deja_stable=True`,
mais confirmation explicite quand même — jamais implicite). Soit
11 motifs distincts, 13 confirmations. `sequence_balayage()` matérialise
cette lecture et la suite de contrat la rejoue intégralement.
**Question** : en P1, la re-confirmation d'un motif stable doit-elle
re-mesurer l'état optique (photodiode) ou relire le registre du
contrôleur ?

## Q2 — « Défaut panneau latéral » : quelle dépendance panneau → modalité ?

L'oracle demande « défaut panneau latéral → RASANTE_GAUCHE en
PatternFault mais DIFFUSE possible ». Or au §16.2 le panneau latéral
surfacique fait « Diffus, zébré, rasant » ET il existe des **barres
rasantes latérales dédiées** (15°).
**Lecture retenue** : la modalité rasante est portée par les barres
dédiées (`BARRE_RASANTE_GAUCHE/DROITE`) — c'est le « panneau latéral »
de l'oracle ; sa panne rend RASANTE_GAUCHE indisponible sans toucher
DIFFUSE. Les panneaux surfaciques (latéraux, supérieur, extrémités)
portent DIFFUSE_POLARISEE et STRUCTUREE_H/V : la panne de l'un d'eux
rend ces trois modalités indisponibles (§25, aucune redondance supposée
— choix conservateur : mieux vaut refuser une acquisition douteuse que
confirmer un éclairage partiel). CONTEXTE (lumière ambiante) ne dépend
d'aucun panneau. Table unique : `PANNEAUX_PAR_MODALITE` dans
`motifs.py`.
**Question** : la perte d'UN panneau surfacique doit-elle vraiment
désactiver DIFFUSE (redondance possible entre panneaux) ou seulement
dégrader les vues couvertes par ce panneau ?

## Q3 — `periode_mm` obligatoire pour STRUCTUREE_*

Le contrat note `periode_mm?` (optionnel dans la forme), la MISSION dit
« periode_mm ≤ 40 […] obligatoires si STRUCTUREE_* ».
**Choix retenu** : `periode_mm` est OBLIGATOIRE pour STRUCTUREE_* (pas
de valeur par défaut cachée dans le fake : la période est un paramètre
de mesure, EXG-ECL-020) et INTERDIT ailleurs, comme `orientation` et
`index_phase`. Le helper `structuree()` propose 40 mm par défaut côté
appelant, jamais côté contrôleur. Borne : 0 < p ≤ 40 (41 mm →
`ValueError` ; 0 ou négatif refusés aussi).

## Q4 — `orientation` redondante avec la modalité

`STRUCTUREE_H` porte déjà l'orientation, et la MISSION exige quand même
le champ `orientation`.
**Choix retenu** : le champ reste obligatoire mais doit être COHÉRENT
(`STRUCTUREE_H` ⇒ `H`, `STRUCTUREE_V` ⇒ `V`) ; toute incohérence est
une `ValueError` à la construction. La redondance devient un contrôle
d'intégrité plutôt qu'une source de divergence.

## Q5 — Sémantique de l'échec de confirmation

**Choix retenus** :
- l'échec injecté lève `PatternFault(raison="echec_confirmation")` et
  n'émet AUCUNE `PatternConfirmed` (EXG-DEV-022/ECL-004) ;
- après l'échec, le motif actif est **invalidé** (état effectif
  inconnu) : re-demander le même motif provoque une vraie
  re-commutation, jamais une « stabilité » héritée d'un état non
  confirmé ;
- `PatternFault` porte toujours la liste — éventuellement vide — des
  modalités indisponibles au moment de la faute (§25).

## Q6 — Compteur d'heures : quels panneaux cumulent ?

EXG-ECL-007 exige un compteur d'heures par panneau ; en horloge logique
il faut décider quand un panneau « fonctionne ».
**Choix retenu** : cumulent le temps logique les panneaux sollicités
par le motif ACTIF (confirmé) ; la fenêtre de commutation est imputée
aux panneaux du motif cible ; aucun cumul sans motif actif (panneaux
éteints) ni après invalidation. Exposé en `heures_ms` (entier exact,
déterministe) + propriété dérivée `heures`.

## Q7 — Pilotage du fake hors du Protocol

Comme pour `io-gateway` (Q2 de sa fiche) : `LightingController` reste
minimal (`set_pattern`, `status`) ; `advance_to`, `t_ms`,
`panne_panneau`, `reparer_panneau`, `injecter_echec_confirmation` et
`journal` sont le PILOTAGE exigé par la suite de contrat, documenté
dans `tests/conftest.py`. En P1, l'implémentation réelle sera
enregistrée dans `FABRIQUES` via un adaptateur offrant ce même
pilotage (banc : horloge réelle, défauts provoqués physiquement).

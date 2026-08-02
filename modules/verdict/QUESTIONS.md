# QUESTIONS — module verdict (vague 2)

Ambiguïtés rencontrées et décisions prises (jamais silencieuses). Chaque
décision est testée. Les arbitrages du gardien (audit tour 1) sont intégrés
en v1.1.0 des règles.

## Q1 — Que signifie « pipeline incomplet » (règle 1) ? [DÉCIDÉ]

La MISSION §2.1 dit « `donnees_suffisantes=False` OU pipeline incomplet →
ANALYSE_IMPOSSIBLE », mais `EntreeVerdict` ne porte pas de champ « pipeline
incomplet » explicite.

**Décision (confirmée à l'audit tour 1)** : pipeline incomplet ⇔ `faces`
vide (le pipeline n'a produit aucune donnée de comparaison par face). Tout
autre signal d'incomplétude amont doit être reflété par l'appelant via
`donnees_suffisantes=False`. Une couverture PARTIELLE (1 à 4 faces) relève
de Q7, pas de la règle 1. Testé : C02, C03,
test_pipeline_incomplet_analyse_impossible, test_faces_vides_reste_analyse_impossible.

## Q2 — `score_recalage_ok=False` avec `comparable=True` ? [DÉCIDÉ]

L'entrée porte deux booléens par face. `contracts/schemas/verdict.schema.json`
précise (EXG-IA-032/033) : « sous le seuil → face NON_COMPARABLE ».

**Décision** : une face est non comparable si `comparable=False` OU
`score_recalage_ok=False` (le OU le plus prudent ; une combinaison
incohérente fournie par l'amont dégrade donc vers A_VERIFIER, jamais vers
CONFORME). Testé : C15, test_recalage_sous_seuil_vaut_non_comparable.

## Q3 — Statuts d'anomalie non cités par les règles [DÉCIDÉ — arbitrage tour 2]

DETECTED, CONFIRMED, REJECTED, NON_EXPLOITABLE, CLOSED n'apparaissent dans
aucune des règles 3–6 de la MISSION.

**ARBITRAGE GARDIEN (tour 2, v1.1.0)** : DETECTED et CONFIRMED rejoignent la
règle 3 → A_VERIFIER. Une détection non triée, ou une confirmation non
classée en PRE_EXISTING / POSSIBLE_NEW_DAMAGE / PERSISTENT_DIRT, est un
triage incomplet : JAMAIS CONFORME. REJECTED, CLOSED et NON_EXPLOITABLE
restent neutres (ils n'activent aucune règle). Testé : C29, C31–C34,
test_statuts_incertains_ou_non_tries_a_verifier ; invariant du balayage
étendu à TO_REVIEW, LOW_CONFIDENCE, DETECTED, CONFIRMED.

## Q4 — `revue_humaine_requise` pour A_VERIFIER ? [DÉCIDÉ]

La MISSION n'impose la revue humaine explicitement que pour
DIFFERENCE_APRES_LAVAGE (EXG-IA-040).

**Décision** : `revue_humaine_requise=True` aussi pour A_VERIFIER — c'est
littéralement une demande de vérification, et EXG-IA-025 associe les
statuts incertains ou non triés à une revue humaine. Tous les autres
verdicts → False. Testé : C12–C18, C32–C33,
test_statuts_incertains_ou_non_tries_a_verifier.

## Q5 — `certifie` face à ANALYSE_IMPOSSIBLE / DOSSIER_INCOMPLET [DÉCIDÉ — arbitrage tour 2]

En v1.0.0, seul le transversal EXG-CYC-023 forçait `certifie=False`.

**ARBITRAGE GARDIEN (tour 2, v1.1.0)** : `certifie=False` OBLIGATOIRE quand
le verdict est DOSSIER_INCOMPLET (EXG-QLT-011, volet « ni certifié ») et
AUSSI quand il est ANALYSE_IMPOSSIBLE — certifier une analyse impossible n'a
pas de sens. Un motif explicite est ajouté dans les deux cas. Le transversal
EXG-CYC-023 (DEGRADED/BYPASS/modes dégradés) reste inchangé et cumulable.
Testé : C01–C11, C39, C40, test_analyse_impossible_jamais_certifiee,
test_vues_invalides_dossier_incomplet, invariant du balayage.

## Q6 — Environnement d'exécution Python [DOCUMENTÉ]

La MISSION exige Python 3.12 ; l'environnement de CI local fournit
Python 3.11.15 (même situation que les modules de la vague 1, dont les .pyc
sont en cpython-311). Le code n'utilise aucune fonctionnalité propre à 3.12
et `requires-python = ">=3.12"` est conservé dans pyproject.toml ; les tests
passent en 3.11 comme en 3.12.

## Q7 — Faces attendues et couverture partielle [DÉCIDÉ — arbitrage tour 2]

Le mapping `faces` peut ne contenir qu'une partie des faces. Les faces
attendues sont LES CINQ de l'énumération FaceVehicule (EXG-GEN-005).

**ARBITRAGE GARDIEN (tour 2, v1.1.0)** : toute face ABSENTE du mapping est
réputée non comparable → règle 3 (A_VERIFIER), listée dans
`faces_non_comparables`, avec motif « couverture faces incomplète ».
`faces` vide reste ANALYSE_IMPOSSIBLE (règle 1, Q1) — dans ce cas aucune
face n'est listée (aucune donnée par face n'existe). Testé : C45–C47,
test_face_absente_listee_avec_motif_couverture, invariant CONFORME du
balayage (couverture 5/5 exigée).

## Q8 — Contrat d'assemblage avec l'aval [DOCUMENTÉ — tour 2]

`contracts/schemas/verdict.schema.json` exige des champs que ce module ne
produit pas : `id`, `passage_id`, `date`, `recalage_par_face` (scores
NUMÉRIQUES par face), `suspendu`.

**Contrat** : ce module produit uniquement le CŒUR DÉCISIONNEL
(`ResultatVerdict` : verdict, version_regles, certifie,
revue_humaine_requise, faces_non_comparables, motifs,
constats_secondaires). L'ORCHESTRATEUR aval assemble l'objet Verdict
complet du contrat : il génère `id`, recopie `passage_id`, horodate `date`
(ce module n'a pas d'accès horloge — pureté), fournit les scores numériques
`recalage_par_face` (l'entrée de ce module n'en reçoit que la forme
booléenne seuillée, `score_recalage_ok`) et gère `suspendu` (EXG-GEN-011 au
niveau du dossier). `version_regles` et `revue_humaine_requise` sont
recopiés tels quels depuis `ResultatVerdict`.

## Q9 — Validation de `confiance` [DÉCIDÉ — tour 2]

**Décision (demande d'audit, point 3)** : `Anomalie.__post_init__` lève
ValueError si `confiance` est NaN ou hors [0, 1] — violation du contrat
d'appel signalée explicitement, jamais de silence. Testé :
tests/test_validation.py.

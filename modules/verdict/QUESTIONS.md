# QUESTIONS — module verdict (vague 2)

Ambiguïtés rencontrées et décisions prises (jamais silencieuses). Chaque
décision est testée ; un arbitrage contraire du gardien ne demandera que de
modifier la table et d'incrémenter VERSION_REGLES.

## Q1 — Que signifie « pipeline incomplet » (règle 1) ?

La MISSION §2.1 dit « `donnees_suffisantes=False` OU pipeline incomplet →
ANALYSE_IMPOSSIBLE », mais `EntreeVerdict` ne porte pas de champ « pipeline
incomplet » explicite.

**Décision** : pipeline incomplet ⇔ `faces` vide (le pipeline n'a produit
aucune donnée de comparaison par face). Tout autre signal d'incomplétude
amont doit être reflété par l'appelant via `donnees_suffisantes=False`.
Testé : C02, C03, test_pipeline_incomplet_analyse_impossible.

## Q2 — `score_recalage_ok=False` avec `comparable=True` ?

L'entrée porte deux booléens par face. `contracts/schemas/verdict.schema.json`
précise (EXG-IA-032/033) : « sous le seuil → face NON_COMPARABLE ».

**Décision** : une face est non comparable si `comparable=False` OU
`score_recalage_ok=False` (le OU le plus prudent ; une combinaison
incohérente fournie par l'amont dégrade donc vers A_VERIFIER, jamais vers
CONFORME). Testé : C15, test_recalage_sous_seuil_vaut_non_comparable.

## Q3 — Statuts d'anomalie non cités par les règles

DETECTED, CONFIRMED, REJECTED, NON_EXPLOITABLE, CLOSED n'apparaissent dans
aucune des règles 3–6 de la MISSION.

**Décision** : application STRICTE de la table — ces statuts sont neutres
pour le verdict (ils n'activent aucune règle). En particulier une anomalie
CONFIRMED seule produit CONFORME, ce qui peut surprendre : dans le flux
§27.3 une anomalie confirmée « nouveau dommage » devrait arriver ici en
POSSIBLE_NEW_DAMAGE ; si le gardien veut que CONFIRMED pèse sur le verdict,
il doit l'ajouter explicitement à une règle (et incrémenter VERSION_REGLES).
Testé : C29, C31–C34.

## Q4 — `revue_humaine_requise` pour A_VERIFIER ?

La MISSION n'impose la revue humaine explicitement que pour
DIFFERENCE_APRES_LAVAGE (EXG-IA-040).

**Décision** : `revue_humaine_requise=True` aussi pour A_VERIFIER — c'est
littéralement une demande de vérification, et EXG-IA-025 associe TO_REVIEW /
LOW_CONFIDENCE à une revue humaine. Tous les autres verdicts → False.
Testé : C12–C18, test_to_review_et_low_confidence_a_verifier.

## Q5 — `certifie` face à ANALYSE_IMPOSSIBLE / DOSSIER_INCOMPLET

Le transversal EXG-CYC-023 est le SEUL cas qui force `certifie=False`.

**Décision** : application stricte — `certifie` reste True pour un verdict
ANALYSE_IMPOSSIBLE ou DOSSIER_INCOMPLET rendu sous politique BLOCK sans mode
dégradé (le champ certifie qualifie les conditions de production, pas la
gravité du verdict). Testé : C01, C05, C07.

## Q6 — Environnement d'exécution Python

La MISSION exige Python 3.12 ; l'environnement de CI local fournit
Python 3.11.15 (même situation que les modules de la vague 1, dont les .pyc
sont en cpython-311). Le code n'utilise aucune fonctionnalité propre à 3.12
et `requires-python = ">=3.12"` est conservé dans pyproject.toml ; les tests
passent en 3.11 comme en 3.12.

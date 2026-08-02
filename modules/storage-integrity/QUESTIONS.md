# QUESTIONS — module storage-integrity (vague 4)

Ambiguïtés rencontrées et décisions prises (jamais silencieuses). Chaque
décision est testée. Audit tour 2 : ACCEPTÉ (30/30 sondes ; la seule
mutation survivante est un équivalent prouvé). Notes R2/R3 = arbitrages du
gardien à documenter, sans changement de code en v1.

## Q1 — Empreintes intermédiaires dans le Sceau [DÉCIDÉ]

La MISSION §1 dit que le Sceau « porte l'empreinte finale + n +
version_algo » (EXG-TRC-003), mais exige aussi que `verifier_dossier`
localise PRÉCISÉMENT la première divergence (index + chemin, EXG-TRC-005).
Avec la seule empreinte finale, la localisation est impossible.

**Décision** : le `Sceau` porte EN PLUS les empreintes intermédiaires
h₀..hₙ₋₁ (`empreintes_chainees`) ; `empreinte` reste la dernière d'entre
elles et les trois champs exigés sont présents. Testé :
test_sceau_porte_empreinte_finale_n_et_version_algo,
test_premiere_divergence_localisee_index_et_chemin.

## Q2 — Types de `horodatage` et `evenement` [DÉCIDÉ]

Non spécifiés par la MISSION. **Décision** : `str` dans les deux cas
(horodatage ISO 8601 libre, non interprété ; événement encodé UTF-8 avant
condensat). Validation : chaînes non vides pour l'horodatage, chaîne
obligatoire pour l'événement (sinon `ValueError`).

## Q3 — Localisation d'une permutation [DÉCIDÉ]

L'oracle exige « permutation de deux entrées → détectée » sans préciser
l'index rapporté. **Décision** : la première position divergente (l'index
minimal des deux entrées permutées), cohérent avec « première divergence »
de EXG-TRC-005. Testé : test_permutation_de_deux_entrees_detectee.

## R2 — Évolution v2 : séparation de domaine feuille/nœud [PLANIFIÉ, arbitrage tour 2]

Le chaînage v1 (`sha256-chaine-v1`) condense feuilles (H(entréeᵢ)) et
nœuds (H(hᵢ₋₁ ‖ H(entréeᵢ))) sans distinction de domaine. Une v2 devra
préfixer les préimages par des tags de domaine (« leaf » / « node ») pour
exclure structurellement toute confusion feuille/nœud, à la manière des
arbres de Merkle certifiés (RFC 6962).

**Statut** : à planifier ; ce sera un changement de `version_algo`
(ex. `sha256-chaine-v2`), donc incompatible par construction avec les
sceaux v1 — `verifier_dossier` refuse déjà toute version inconnue
(test_version_algo_inconnue_refusee_pas_de_verification_silencieuse).
Aucun changement de code en v1.

## R3 — Défense en profondeur : vérifier la chaîne avant `journal_append` [NON RETENU v1, arbitrage tour 2]

Option envisagée : `journal_append` pourrait rejouer `verifier_journal`
sur le journal reçu et refuser d'étendre un journal déjà falsifié.

**Statut** : non retenu en v1. L'audit a prouvé que la falsification reste
localisée sans cette garde (100 appends, falsification de l'entrée 50 →
échec exactement à 50, y compris après appends ultérieurs, le chaînage
aval dépendant de l'empreinte amont). La garde ajouterait un coût O(n) à
chaque append pour un bénéfice de détection nul en logique pure. Tracé
comme option de défense en profondeur si un profil d'appelant non fiable
apparaît (activation possible sans changement d'algorithme ni de
`version_algo`).

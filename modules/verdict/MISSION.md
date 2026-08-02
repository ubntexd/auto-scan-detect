# MISSION — verdict

> Fiche du gardien des contrats. Version 1.0 — vague 2. Plafond 3 tours.

## 1. Objet

Implémenter la **production du verdict** (§29 du CDC) comme une **table de
décision pure** : les règles sont explicites, versionnées, auditables —
jamais apprises (EXG-IA-041). Python 3.12, stdlib uniquement, aucune E/S.

```python
produire_verdict(entree: EntreeVerdict) -> ResultatVerdict
```

`EntreeVerdict` (dataclass gelée) porte : politique (PolitiqueDefaillance),
dossier_complet: bool, vues_obligatoires_valides: bool, modes_degrades:
tuple[str,...], donnees_suffisantes: bool, faces: mapping face →
(score_recalage_ok: bool, comparable: bool), anomalies: tuple d'Anomalie
(classe: ClasseAnomalie, statut: StatutAnomalie, face, confiance: float).
Enums = ceux de `contracts/schemas/enums.schema.json`, valeurs EXACTES.

`ResultatVerdict` porte : verdict (enum Verdict), version_regles: str
(constante VERSION_REGLES="1.0.0" du module), certifie: bool,
revue_humaine_requise: bool, faces_non_comparables: tuple, motifs: tuple
de chaînes explicatives, constats_secondaires: tuple (verdicts non retenus
mais observés).

## 2. Règles de décision (ordre de priorité STRICT — décision du gardien)

1. `donnees_suffisantes=False` OU pipeline incomplet → **ANALYSE_IMPOSSIBLE**
   (EXG-GEN-011 : jamais de verdict affirmatif).
2. `vues_obligatoires_valides=False` OU `dossier_complet=False` →
   **DOSSIER_INCOMPLET** (EXG-QLT-011).
3. Une anomalie en TO_REVIEW ou LOW_CONFIDENCE, OU une face non
   comparable → **A_VERIFIER** (EXG-IA-025, EXG-IA-033).
4. Une anomalie POSSIBLE_NEW_DAMAGE → **DIFFERENCE_APRES_LAVAGE**, avec
   `revue_humaine_requise=True` OBLIGATOIRE et un motif rappelant que ce
   verdict n'établit AUCUNE responsabilité (EXG-IA-040).
5. Une anomalie PERSISTENT_DIRT → **NOUVEAU_LAVAGE_RECOMMANDE**.
6. Une anomalie PRE_EXISTING (et rien au-dessus) → **DEFAUT_PREEXISTANT**.
7. Sinon → **CONFORME** (exige : toutes faces comparables, dossier complet).

Transversal : politique DEGRADED ou BYPASS, ou modes_degrades non vide →
`certifie=False` TOUJOURS, avec mention du mode dans motifs (EXG-CYC-023).
Les verdicts non retenus de rang inférieur vont dans constats_secondaires.

## 3. Exigences assignées (chacune → test marqué @pytest.mark.exigence)

EXG-IA-040, EXG-IA-041 (VERSION_REGLES exposée + règles = code lisible,
pas de ML), EXG-IA-042 (version_regles dans chaque résultat), EXG-GEN-011,
EXG-CYC-023, EXG-IA-033, EXG-IA-025, EXG-QLT-011. (8)

## 4. Oracle

1. Table de cas : ≥ 40 cas couvrant chaque règle ET chaque paire de
   priorités adjacentes (le cas qui départage la règle N de la règle N+1).
2. Propriétés par balayage seedé (≥ 2000 entrées générées, random.Random(42)) :
   jamais CONFORME avec face non comparable / dossier incomplet / TO_REVIEW ;
   jamais un verdict ≠ ANALYSE_IMPOSSIBLE quand donnees_suffisantes=False ;
   DIFFERENCE_APRES_LAVAGE ⇒ revue_humaine_requise=True ;
   DEGRADED/BYPASS ⇒ certifie=False ; version_regles présent partout.
3. Déterminisme : même entrée → même sortie (pas d'état).

## 5. Interdits

Rien hors modules/verdict/ ; aucun import d'autre module ; contracts/ en
lecture seule ; aucune E/S, time, random non seedé en production ; AUCUNE
logique apprise. Ambiguïté → QUESTIONS.md, jamais de décision silencieuse.

## 6. Acceptation

pytest vert < 30 s · 8/8 EXG marquées · propriétés du §4 vérifiées ·
mutation ≥ 90 % · structure src/verdict + tests + pyproject.toml
(marqueur exigence déclaré).

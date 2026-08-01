# MISSION — orchestrator

> Fiche de mission rédigée par le chef de projet (gardien des contrats).
> Version 1.0 — vague 1. Plafond : **3 tours de PR** ; au 4ᵉ rejet la PR est
> parquée et le problème remonte comme question de spécification.

## 1. Objet

Implémenter la **machine à états du portique** et le **cycle de vie du
dossier** (§20 du CDC) comme une bibliothèque **pure** : aucune E/S, aucun
réseau, aucun accès disque, aucune horloge. La fonction de transition prend
un état, un événement et des gardes déjà évaluées ; elle rend le nouvel état
et une liste d'actions à exécuter par l'appelant.

```python
step(state: EtatPortique, event: Evenement, gardes: Gardes) -> Transition
# Transition = (etat_suivant: EtatPortique, actions: tuple[Action, ...])
```

Deux automates **distincts** (EXG-CYC-004) :
- `PortiqueMachine` — états `EtatPortique` de `contracts/schemas/enums.schema.json` ;
- `DossierMachine` — états `EtatDossier` ; plusieurs dossiers peuvent être
  simultanément en `WAITING_AFTER`.

## 2. Contrat

- **Types** : uniquement ceux de `contracts/` (énumérations `EtatPortique`,
  `EtatDossier`, `PolitiqueDefaillance`). Aucun type métier local qui
  duplique un type de contrat.
- **Entrées d'horloge et compteurs d'essais** : passés en paramètres
  (`Gardes`), jamais lus depuis `time`/`datetime` dans le module.
- **Publication d'état** (EXG-CYC-003) : modélisée comme une `Action`
  retournée (`PublierEtat`), jamais comme une E/S du module.
- La matrice de référence est la table **§20.2 du CDC, intégralement**, y
  compris : essais < 2 / ≥ 2 en `POSITION_CHECK`, essais < 3 / ≥ 3 en
  `STABILITY_CHECK`, `INSPECTION_FAILURE_POLICY` en `BEFORE_PROCESSING`,
  arrêt d'urgence depuis **tout** état, maintenance seulement sans cycle
  actif, réarmement `EMERGENCY_STOP → SELF_TEST` obligatoire.

## 3. Exigences assignées (chacune → au moins un test marqué)

| Exigence | Attendu dans ce module |
|---|---|
| `EXG-CYC-001` | Toute transition hors matrice lève `TransitionInterdite` ET produit un enregistrement d'anomalie logicielle (structure retournée, pas loguée) |
| `EXG-CYC-002` | Chaque `Transition` porte (état, événement, horodatage fourni par l'appelant) sous forme d'enregistrement journalisable |
| `EXG-CYC-003` | Action `PublierEtat` émise à chaque changement d'état |
| `EXG-CYC-004` | Deux automates séparés ; test avec ≥ 3 dossiers simultanés en `WAITING_AFTER` pendant que le portique retraite un véhicule |
| `EXG-CYC-020` | Garde d'autorisation de lavage : les 6 conditions, testées une à une |
| `EXG-CYC-021` | Comportement piloté par `PolitiqueDefaillance` (BLOCK/DEGRADED/BYPASS) |
| `EXG-CYC-030` | Tout passage en mode dégradé produit une action de déclaration explicite |
| `EXG-CYC-031` | Aucun chemin ne produit un état « complet » avec un pipeline incomplet |
| `EXG-PHY-043` | 2 échecs de positionnement → poursuite avec marquage « positionnement non conforme » |
| `EXG-GEN-011` | Données insuffisantes → verdict suspendu, jamais affirmatif |

## 4. Oracle — comment tu sais que tu as fini

1. La matrice §20.2 est transcrite en **table de test** (une entrée par
   ligne de la matrice) : chaque transition légale est vérifiée.
2. **Propriété inverse** : pour tout couple (état, événement) absent de la
   matrice, `TransitionInterdite` est levée — testé par énumération
   exhaustive du produit cartésien états × événements.
3. Couverture des transitions : **100 %** (c'est atteignable, le module est
   pur).
4. Scénario complet rejoué : approche → avant → lavage → retour → après →
   rapport, portique redevenu `READY` dès la sortie du véhicule.

## 5. Technique

- Python 3.12, **stdlib uniquement** (dataclasses gelées, enums). Aucune
  dépendance externe hors `pytest` (dev).
- Arborescence : `modules/orchestrator/src/orchestrator/`,
  `modules/orchestrator/tests/`, `modules/orchestrator/pyproject.toml`.
- Chaque test porte son exigence :
  `@pytest.mark.exigence("EXG-CYC-001")` (enregistrer le marqueur dans
  `pyproject.toml` pour éviter les warnings). Un test sans marqueur est
  toléré ; une exigence du §3 sans test est un échec d'acceptation.

## 6. Interdits

- Aucune modification hors de `modules/orchestrator/` — le CI rejette.
- Aucun import d'un autre module ; `contracts/` en lecture seule.
- Aucune E/S, aucun `time.time()`/`datetime.now()`, aucun aléa non seedé.
- Ne pas toucher aux tests d'un autre module, ni aux fixtures, ni au CI.
- Ne pas « simplifier » la matrice : si une ligne du §20.2 te semble
  incohérente, ouvre une PR de question (fichier `QUESTIONS.md` dans ton
  module) au lieu de décider seul.

## 7. Acceptation (mécanique)

N0 vert < 30 s · 10/10 exigences couvertes par un test marqué · couverture
transitions 100 % · score de mutation ≥ 90 % (mutmut, lancé par le chef de
projet après ta PR) · 2 tours d'audit consécutifs à vide · contrat inchangé.

## 8. Livraison

Branche `module/orchestrator`, PR vers `main`, titre
`feat(orchestrator): machine à états §20 (vague 1)`. Description : liste des
exigences couvertes + toute déviation. Tests verts localement AVANT le push.

## Annexe — matrice §20.2 (référence d'implémentation)

| État courant | Événement | Garde | État suivant | Action |
|---|---|---|---|---|
| OFFLINE | mise_sous_tension | — | STARTING | démarrer_services |
| STARTING | services_demarres | — | SELF_TEST | lancer_autotest |
| SELF_TEST | autotest_ok | tous sous-systèmes nominaux | READY | publier_etat |
| SELF_TEST | autotest_partiel | sous-système non critique KO | DEGRADED | alerte + capacité déclarée |
| SELF_TEST | autotest_ko | sous-système critique KO | FAULT | alerte critique |
| READY | detection_approche | aucun cycle en cours | VEHICLE_APPROACH | créer dossier |
| VEHICLE_APPROACH | vehicule_en_zone | un seul véhicule | POSITIONING | guidage |
| VEHICLE_APPROACH | deux_vehicules | — | REPOSITION | message séparation |
| POSITIONING | arret_detecte | — | POSITION_CHECK | mesure pose |
| POSITION_CHECK | pose_conforme | tolérances EXG-PHY-040 | STABILITY_CHECK | — |
| POSITION_CHECK | pose_non_conforme | essais < 2 | REPOSITION | consigne conducteur |
| POSITION_CHECK | pose_non_conforme | essais ≥ 2 | SCANNING_SWEEP | marquage « positionnement non conforme » |
| STABILITY_CHECK | stable | EXG-PHY-044 | SCANNING_SWEEP | armement terminaux |
| STABILITY_CHECK | instable | essais < 3 | STABILITY_CHECK | consigne « moteur coupé » |
| STABILITY_CHECK | instable | essais ≥ 3 | RETRY | incident |
| SCANNING_SWEEP | sequence_terminee | — | SWEEP_PROCESSING | transfert fond |
| SWEEP_PROCESSING | qualite_conforme | EXG-QLT-* | SCANNING_TARGET | liste zones |
| SWEEP_PROCESSING | qualite_insuffisante | essais < 2 | RETRY | reprise |
| SWEEP_PROCESSING | qualite_insuffisante | essais ≥ 2 | SCAN_COMPLETE | dossier incomplet |
| SCANNING_TARGET | sequence_terminee | — | SCAN_COMPLETE | — |
| SCANNING_TARGET | aucune_zone | liste vide | SCAN_COMPLETE | — |
| SCAN_COMPLETE | scan_avant | — | BEFORE_PROCESSING | analyse IA |
| SCAN_COMPLETE | scan_apres | — | (dossier) AFTER_PROCESSING | analyse IA |
| BEFORE_PROCESSING | analyse_terminee | conditions EXG-CYC-020 | WASH_AUTHORIZED | notifier ROHAN-Wash |
| BEFORE_PROCESSING | analyse_terminee | conditions non réunies | DEGRADED | appliquer POLICY |
| WASH_AUTHORIZED | vehicule_sorti | — | READY (portique) ; dossier → WAITING_AFTER | libération |
| (dossier) WAITING_AFTER | retour_identifie | dossier avant trouvé | POSITIONING (portique) | reprise en scan après |
| (dossier) WAITING_AFTER | delai_depasse | > AFTER_SCAN_TIMEOUT | REPORT_READY | dossier clos incomplet |
| (dossier) AFTER_PROCESSING | analyse_terminee | — | COMPARING | recalage |
| (dossier) COMPARING | comparaison_terminee | score recalage ≥ seuil | REPORT_READY | verdict + rapport |
| (dossier) COMPARING | comparaison_terminee | score recalage < seuil | REPORT_READY | verdict suspendu, « à vérifier » |
| tout état | arret_urgence | — | EMERGENCY_STOP | coupure matérielle |
| tout état | demande_maintenance | aucun cycle actif | MAINTENANCE | — |
| EMERGENCY_STOP | rearmement_manuel | acquittement opérateur | SELF_TEST | autotest complet |

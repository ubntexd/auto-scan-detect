# QUESTIONS — io-gateway (vague 2)

Points de la MISSION et du contrat `site-io.md` dont la transcription
exige une interprétation. Conformément à la pratique de la vague 1, les
choix sont documentés ici au lieu d'être décidés silencieusement ;
chacun est réversible sans toucher au contrat.

## Q1 — Double horodatage : `t_ms` de l'événement vs `t_ms` du scénario

La MISSION demande des événements « dataclasses gelées, horodatage
logique t_ms » ET un scénario `Sequence[tuple[int, EvenementSite]]`
— deux porteurs possibles du même temps.
**Choix retenu** : le `t_ms` du couple du scénario fait foi ; le fake
estampille l'événement à la construction (`dataclasses.replace(evt,
t_ms=t)`). L'appelant peut donc écrire `(4_000, VehicleStopped(x_mm=60.0))`
sans répéter le temps, et l'événement délivré porte toujours l'horodatage
du scénario (source de vérité unique, aucune incohérence possible).
**Question** : faut-il au contraire REFUSER un événement dont le `t_ms`
pré-rempli diffère du temps du scénario ?

## Q2 — `advance_to` et `journal` hors du Protocol `SiteIO`

Le contrat ne liste que `evenements/display/barrier_request/beep` ;
`advance_to` (horloge logique) et `journal` sont le PILOTAGE du fake.
**Choix retenu** : `SiteIO` reste minimal (surface d'API auditée par
introspection) ; la suite de contrat exige en plus `advance_to` et
`journal` de l'objet sous test, documentés dans `tests/conftest.py`.
En P1, l'implémentation réelle sera enregistrée dans le registre
`FABRIQUES` via un adaptateur offrant ce même pilotage.

## Q3 — Pictogrammes : identifiants symboliques, pas de glyphes

EXG-CAP-016 exige texte + pictogramme.
**Choix retenu** : le pictogramme est un identifiant symbolique stable
(`"fleche_avant"`, `"main_stop"`, …) que l'afficheur matériel mappera
vers son bitmap en P1. Un glyphe Unicode serait un choix de rendu
prématuré et fragile.

## Q4 — Couleur de feu portée par `MessageAfficheur`

Le contrat mentionne le feu tricolore (EXG-CAP-016) mais n'expose
aucune commande de feu dans `SiteIO`.
**Choix retenu** : la couleur du feu est un attribut DÉRIVÉ du message
(`couleur_feu`), canal strictement redondant — le test EXG-CAP-016
vérifie que plusieurs messages partagent une même couleur (la couleur
seule ne peut pas porter l'information) et que texte et pictogramme
sont toujours présents et uniques. Pas de méthode `set_feu` : le fake
allume le feu comme conséquence du `display`.

## Q5 — Sémantique de délivrance des événements

**Choix retenus** :
- horloge initiale à 0 ; `advance_to` monotone au sens large (revenir
  en arrière lève `ValueError`, avancer « sur place » est permis) ;
- `evenements()` délivre à l'appel (consommation immédiate) tous les
  événements d'horodatage ≤ horloge, dans l'ordre du scénario, chacun
  une seule fois ; l'itérateur retourné est un instantané (une
  consommation partielle ne « perd » aucun événement déjà délivré,
  ils sont au journal) ;
- le scénario doit être à horodatages croissants au sens large
  (`ValueError` sinon) : « l'ordre du scénario » et l'ordre temporel ne
  peuvent pas diverger.

## Q6 — EXG-CAP-002 : quels événements infirment l'immobilité ?

**Choix retenu** : `EVENEMENTS_MOUVEMENT = (VehicleInZone, VehicleLeft)`
— un mouvement du véhicule suivi après son arrêt. `VehicleApproaching`
et `SecondVehicleDetected` concernent un AUTRE véhicule et n'infirment
pas l'immobilité du véhicule arrêté ; `PersonInZone` suspend le cycle
(EXG-CAP-005) mais ne remet pas en cause l'immobilité du véhicule.
L'aide `immobilite_confirmee(evts, t_arret_ms, t_ms)` encode cette
règle pour l'orchestrateur et les tests.

## Q7 — Priorité entre réponses barrière scriptées et défaut

Le fake répond « ACCEPTE/REFUSE/DEFAUT selon le scénario ».
**Choix retenu** : la file `reponses_barriere` (FIFO) est PRIORITAIRE ;
à défaut, `DEFAUT` si la barrière est en défaut (événement
`BarrierFault` délivré ou `injecter_defaut_barriere()`), sinon
`ACCEPTE`. La priorité de la file permet de scripter une réparation
ponctuelle sans méthode `retablir_*` supplémentaire (surface minimale).

## Q8 — « Capteur muet » : fenêtre de suppression

**Choix retenu** : `injecter_capteur_muet(t_debut_ms, t_fin_ms=None)`
supprime les événements dont l'horodatage tombe dans `[t_debut, t_fin]`
(fin incluse ; `None` = jusqu'à la fin). Les événements supprimés sont
journalisés (`EVENEMENT_SUPPRIME`) : le silence du capteur est
observable par les tests. L'injection doit être déclarée avant la
consommation de la fenêtre (le passé déjà délivré n'est pas réécrit).
**Question** : faut-il un mutisme PAR capteur (ex. seul le télémètre
muet) plutôt que global ? Ajout possible par un filtre sur les types
d'événements, sans changer le contrat.

## Q9 — Mutation ≥ 85 % (acceptation §6)

Aucun outil de mutation n'est disponible dans l'environnement (stdlib
seule, pas de dépendance installable). Le score n'a donc PAS été mesuré.
La suite est conçue pour y résister : validations de bornes testées aux
limites exactes (20.0/20.1 mm, 0/100 %), journal comparé entrée par
entrée, ordre et unicité de délivrance vérifiés, surface d'API en liste
blanche stricte.

## Q10 — Python 3.12 demandé, 3.11 disponible

L'environnement d'exécution fournit Python 3.11 (comme en vague 1 :
les caches de l'orchestrator sont en cpython-311). `pyproject.toml`
déclare `requires-python = ">=3.12"` conformément à la MISSION ; le
code n'utilise aucune syntaxe propre à 3.12 et la suite passe en 3.11.

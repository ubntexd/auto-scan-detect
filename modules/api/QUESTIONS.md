# QUESTIONS — module api (vague 5)

Ambiguïtés rencontrées et décisions prises (jamais silencieuses). Chaque
décision est testée.

## Q1 — Où vit la recherche par plaque ? [DÉCIDÉ]

Le §34.1 du CDC définit `GET /vehicles/search`, mais la MISSION exclut les
routes `vehicles` du périmètre v1 tout en exigeant (EXG-API-014) que « les
recherches par plaque passent en POST body ».

**Décision** : la recherche v1 porte sur les passages :
`POST /api/v1/passages/search` avec corps `{"plaque": ...}`. Aucune route
`GET .../search` n'existe (testé :
test_il_n_existe_aucune_route_get_de_recherche) et l'introspection OpenAPI
vérifie qu'aucun paramètre de query déclaré ne porte un nom sensible.
`GET /vehicles/search` reviendra en P3, en POST, avec le vrai stockage.

## Q2 — Matrice rôle minimal par route [DÉCIDÉ]

L'ANNEXE B compte 8 rôles ; la MISSION en impose 4 (operateur/controleur/
admin/partenaire) sans donner le rôle minimal de chaque route.

**Décision** (moindre privilège, source unique `securite.MATRICE_ACCES`) :
- consultation + conduite du cycle (passages, scans, devices, system
  health/state, wash authorize/reject) : `operateur` — aligné sur
  EXG-IHM-004 (l'opérateur relance un scan) ;
- `validate` d'inspection et `status` d'anomalie : `controleur` — ANNEXE B
  réserve la « validation anomalie » au Contrôleur qualité ;
- journal des appels : `admin` seul ;
- `partenaire` (accès « Limitée », profil ROHAN-Wash) : uniquement
  passages/search, inspections/{id}/results, system/health, wash/status
  (EXG-INT-005/008). La hiérarchie interne est operateur < controleur <
  admin ; `partenaire` est hors hiérarchie (liste blanche explicite).
  Testé par une matrice attendue écrite à la main (oracle indépendant),
  22 routes × 4 rôles.

## Q3 — « Journal en mémoire consultable » [DÉCIDÉ]

La MISSION ne dit pas par quel canal le journal EXG-API-013 se consulte.

**Décision** : deux canaux — `app.state.journal` (objet `JournalAppels`
injectable/consultable en test) et une route hors liste §34.1,
`GET /api/v1/system/journal`, réservée à `admin`. Une entrée est écrite
APRÈS l'envoi de la réponse : la consultation du journal est elle-même
journalisée, mais n'apparaît pas dans sa propre réponse (testé).

## Q4 — Sémantique de `POST /passages/{id}/close` [DÉCIDÉ]

Non précisée. **Décision** : clôture administrative — l'état passe à
`CLOS_INCOMPLET` (EtatDossier du contrat) sauf si le dossier est déjà
`REPORT_READY` ; `clos_le` est horodaté par l'horloge injectée. Les
transitions fines de l'automate restent la propriété de l'orchestrateur.

## Q5 — Portée du garde-fou EXG-API-014 [DÉCIDÉ]

**Décision** : middleware global qui refuse (400, motif explicite citant
EXG-API-014) toute clé de query string d'une liste de noms sensibles
(plaque, immatriculation, telephone, nom, email, client…), insensible à la
casse, sur TOUTES les routes, AVANT l'authentification — la donnée
personnelle est refusée même quand l'appel serait un 401. Les paramètres
non sensibles restent admis. Une liste noire ne prouve pas l'absence de
fuite par un nom imprévu : en complément, l'introspection OpenAPI impose
qu'aucune route ne DÉCLARE de paramètre de query sensible.

## Q6 — `wash/authorize` et `wash/reject` sont des AVIS [DÉCIDÉ]

EXG-INT-005 : le maître de l'autorisation est ROHAN-Wash. **Décision** :
ces routes enregistrent un avis (`AUTORISE`/`REFUSE`) consultable via
`GET /wash/status` (accessible au partenaire) ; le motif est OBLIGATOIRE
pour un refus, optionnel pour une autorisation.

## Q7 — Jeton d'accès à durée limitée (EXG-API-010) [HORS PÉRIMÈTRE v1]

EXG-API-010 mentionne aussi un jeton utilisateur à durée limitée ; la
MISSION v1 ne retient que la clé API machine `X-Api-Key`. Le jeton (et
EXG-API-012 : rotation, révocation, limitation de débit) viendra avec la
couche services P3. Tracé, aucune décision de conception prise ici.

# ci — pipeline N0–N3

Workflow : `.github/workflows/ci.yml` (check requis : `gates`).

| Porte | Contenu | Matériel |
|---|---|---|
| N0 | tests unitaires par module (`modules/*/tests/`) | aucun |
| N1 | tests de contrat (fake ET réel — le réel hors CI, sur banc) | fake seul en CI |
| N2 | intégration (à venir avec la couche services) | aucun |
| N3 | rejeu de passages enregistrés (à venir avec portique-sim) | aucun |

Règles :
- validation de tous les schémas `contracts/schemas/` à chaque exécution ;
- chaque test porte un marqueur `@exigence("EXG-XXX-NNN")` ; le CI extrait
  la couverture et génère `fleet-state.json` (contrat :
  `contracts/schemas/fleet-state.schema.json`) ;
- un test N0–N3 qui exige GPU/portique/réseau est un bug de conception.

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

## Garde-fou de chemin (compense le retrait de la revue GitHub)

Aucun compte tiers ne pouvant approuver les PR (compte unique), l'exigence
« 1 approbation » a été retirée de la protection de branche. En
compensation, le CI applique mécaniquement deux règles avant `gates` :

- une PR qui touche `contracts/`, `fixtures/` ou `.github/` doit venir
  d'une branche `gardien/*` ;
- une PR qui touche `modules/` ne touche qu'**un seul** module (ou
  `dashboard/`), jamais deux à la fois.

Le job échoue sinon — c'est le job `path-guard`, requis avant `gates`.

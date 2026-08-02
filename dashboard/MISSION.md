# MISSION — dashboard
> Gardien, v1.0 — vague 6. Plafond 3 tours.
## 1. Objet
Générateur de l'état de flotte : produit fleet-state.json CONFORME à
contracts/schemas/fleet-state.schema.json à partir du dépôt lui-même.
Python stdlib + jsonschema (dev).
```python
generer_etat(racine_depot: Path, horodatage: str, tour: int) -> dict
```
- Parcourt modules/*/ : présence de src/ et tests/ → statut ; extrait les
  marqueurs @exigence des tests ; compte les tests.
- CONSOMMATEUR pur : lit le dépôt, n'exécute RIEN (les portes N0-N3 lui
  sont FOURNIES en paramètre, produites par le CI). Jamais de mutation.
- Sortie validée contre le schéma (jsonschema en dev).
- Exception documentée : lecture seule du système de fichiers autorisée.
## 2. EXG : contrat = fleet-state.schema.json ; tests marqués
@exigence("EXG-GEN-015").
## 3. Oracle : dépôt réel → JSON valide, ≥ 14 modules détectés, marqueurs
cohérents avec grep ; dépôt minimal forgé (tmp) → comptes exacts ;
déterminisme.
## 4. Standard. pytest < 30 s. Code dans dashboard/src + dashboard/tests.

# contracts — RÉSERVÉ AU GARDIEN DES CONTRATS

Ce répertoire est la **source unique des types métier**. Aucun module ne
définit ses propres types : tout passe par ces schémas (JSON Schema 2020-12)
et ces interfaces. Toute PR touchant ce répertoire exige l'approbation du
gardien (CODEOWNERS).

## Versionnement

- Version courante : fichier `VERSION` (semver).
- **Compatibilité ascendante obligatoire** en mineure : un dossier produit
  en 1.0 doit rester lisible en 1.x (EXG-DAT-024). Ajouter des champs
  optionnels est permis ; retirer ou renommer un champ requis est une
  majeure, décidée par le gardien uniquement.
- Chaque schéma porte son `$id` versionné (`autoscan://contracts/<nom>/<version>`).

## Contenu

| Fichier | Objet | Exigences clés |
|---|---|---|
| `schemas/enums.schema.json` | Toutes les énumérations | §20.1, §27, §29, EXG-QLT-010 |
| `schemas/image.schema.json` | Métadonnées d'image | EXG-DEV-023, EXG-PHY-012/023 |
| `schemas/scan.schema.json` | Séquence d'acquisition | §21, EXG-CYC-015/019 |
| `schemas/passage.schema.json` | Dossier de passage | EXG-TRC-001, EXG-CYC-004 |
| `schemas/anomaly.schema.json` | Anomalie | EXG-IA-021/022 |
| `schemas/verdict.schema.json` | Verdict | §29, EXG-IA-040/041/042 |
| `schemas/telemetry.schema.json` | Télémétrie terminal | EXG-DEV-043 |
| `schemas/calibration.schema.json` | Étalonnage | EXG-DEV-010..014 |
| `schemas/fleet-state.schema.json` | Contrat du tableau de bord | — |
| `interfaces/capture-device.md` | Interface CaptureDevice | EXG-GEN-013 |
| `interfaces/lighting-controller.md` | Interface LightingController | EXG-DEV-022 |
| `interfaces/site-io.md` | Interface SiteIO | EXG-CAP-* |

## Point ouvert (v1.x)

`CategorieVehicule` est un **placeholder** : à verrouiller sur l'énumération
réelle de l'API ROHAN-Wash avant la vague d'intégration (EXG-INT-003).

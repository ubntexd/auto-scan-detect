# MISSION — portique-sim
> Fiche du gardien. v1.0 — vague 3. Plafond 3 tours.
> STATUT SPÉCIAL : composition root — SEUL module autorisé à importer les
> autres modules (orchestrator, io_gateway, qc, deflectometry, detect_fuse,
> registration, verdict) via leurs API publiques. C'est le banc N3.

## 1. Objet
Rejouer un **passage complet simulé** de bout en bout, en pur logiciel :
approche → positionnement → scan AVANT (images synthétiques → qc) →
lavage → retour → scan APRÈS → déflectométrie (bosse synthétique) →
fusion → recalage → verdict. Piloté par la machine à états réelle
(orchestrator) et le fake SiteIO (io_gateway), horloge logique.

```python
rejouer_passage(scenario: ScenarioPassage, config) -> DossierSimule
```
`DossierSimule` : trace des transitions portique ET dossier, statuts qc de
chaque vue, anomalies fusionnées, résultat de recalage, verdict final,
journal complet ordonné.

## 2. Scénarios obligatoires (bibliothèque livrée)
S1 nominal propre → CONFORME. S2 bosse apparue à l'APRÈS (absente avant)
→ DIFFERENCE_APRES_LAVAGE + revue humaine. S3 vue obligatoire dégénérée
(image 0×0) au scan avant → DOSSIER_INCOMPLET, jamais certifié. S4 recalage
dégradé (points bruités au-delà du seuil) → A_VERIFIER, face NON_COMPARABLE.
S5 véhicule repart en plein scan (FakeSiteIO) → TransitionInterdite gérée,
dossier non complet. S6 salissure persistante confirmée → 
NOUVEAU_LAVAGE_RECOMMANDE.

## 3. EXG assignées (prouvées EN INTÉGRATION, pas en unitaire)
EXG-GEN-006 (multi-images multi-modalités dans le passage), EXG-GEN-007
(ordre qc AVANT analyse vérifié au journal), EXG-GEN-011 (S4), EXG-CYC-004
(portique redevient READY pendant que le dossier vit — 2 dossiers
entrelacés dans un scénario S7), EXG-QLT-011 (S3). (5)

## 4. Oracle
Chaque scénario S1–S7 aboutit au verdict attendu ET le journal prouve
l'ordre (qc avant fusion, fusion avant verdict, transitions légales
uniquement). Déterminisme : deux rejeux → traces identiques. Durée totale
suite < 120 s (utiliser des images réduites 512×384 pour la déflectométrie).

## 5. Interdits
Rien hors modules/portique-sim/ ; imports des autres modules par
sys.path/pythonpath des src/ voisins (documente le mécanisme dans le
pyproject) ; ne modifie AUCUN autre module — si une API voisine te manque
ou te semble fausse, QUESTIONS.md et scénario xfail, jamais de correctif
chez le voisin.

## 6. Acceptation
pytest < 120 s, 5/5 EXG, les 7 scénarios verts (ou xfail documenté =
question au gardien).

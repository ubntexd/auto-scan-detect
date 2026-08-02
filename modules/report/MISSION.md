# MISSION — report
> Gardien, v1.0 — vague 5. Plafond 3 tours.
## 1. Objet
Génération des rapports (§3.1 : JSON / ZIP ; PDF simple). pip install
reportlab autorisé pour le PDF. Entrées = structures des modules amont
(DossierSimule-like : verdict, anomalies, statuts qc, sceau).
```python
generer_json(dossier) -> bytes      # canonique, trié, reproductible
generer_zip(dossier, pieces: dict[str, bytes]) -> bytes
generer_pdf(dossier) -> bytes
```
- MENTIONS OBLIGATOIRES dans les 3 formats (EXG-TRC-010, EXG-PHY-051,
  §2.1) : « constat technique — ne constitue ni expertise automobile, ni
  expertise judiciaire, ni décision d'assurance » ; seuils de détectabilité
  applicables (table §10 depuis config) ; modes dégradés éventuels ; zones
  non exploitables ; référence d'intégrité (empreinte du sceau, EXG-TRC-006).
- EXG-CYC-023 : dossier non certifié → mention visible « rapport non
  certifié — mode <X> » dans les 3 formats.
- JSON canonique : mêmes données → mêmes octets (tri des clés, pas
  d'horodatage de génération DANS le contenu — il est passé en paramètre).
- ZIP : arborescence stable, un manifest.json listant les pièces + sha256.
- PDF : simple mais lisible (titre, verdict, tableau anomalies, mentions).
## 2. EXG : TRC-006, TRC-010, PHY-051, CYC-023 (+GEN-010 scores affichés). (5)
## 3. Oracle : JSON bit-à-bit reproductible ; mentions présentes dans les 3
formats (PDF : extraction texte) ; sceau absent → refus explicite de générer
un rapport « certifié » ; ZIP relu et manifest vérifié contre sha ;
dossier dégradé → mention non certifié.
## 4. Standard. pytest < 60 s, 5/5, mutation ≥ 85 %.

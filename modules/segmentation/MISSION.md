# MISSION — segmentation
> Gardien, v1.0 — vague 6. Plafond 3 tours.
> PÉRIMÈTRE : interface d'inférence + STUB déterministe + harnais
> d'évaluation. Le VRAI modèle attend le jeu de données TP-04 (EXG-DAT-002).
## 1. Objet
Interface stable EXG-IA-002 pour la segmentation §26.2. numpy seul.
```python
class Segmenteur(Protocol):
    def segmenter(self, image: ndarray) -> CarteSegmentation
    @property def version(self) -> str
CarteSegmentation : masque ndarray[H,W] d'entiers + mapping label→ZoneFonctionnelle
```
- ZoneFonctionnelle : enum des 15 zones EXG-IA-010 EXACTEMENT.
- StubSegmenteur : configurable par régions rectangulaires (scriptable) —
  déterministe, version "stub-1.0.0".
- Harnais d'évaluation (EXG-DAT-021) : evaluer(segmenteur, jeu) → IoU par
  classe + matrice de confusion, sur un jeu = paires (image, vérité
  terrain) fournies en mémoire ; rapport comparable entre deux versions
  (non_regression(seg_a, seg_b, jeu, seuil_points) → verdict par classe,
  EXG-DAT-022 : dégradation > 2 points → BLOQUE).
- Routage de versions (EXG-IA-003/004) : Registre {version→Segmenteur},
  bascule et retour arrière par simple changement de clé active.
## 2. EXG : IA-002, IA-003, IA-004, IA-010, DAT-021, DAT-022. (6)
## 3. Oracle : stub exact sur régions connues (IoU=1) ; IoU calculé
vérifié à la main sur cas 4×4 ; non-régression : version dégradée de 3
points → BLOQUE, 1 point → PASSE ; retour arrière restitue les sorties
précédentes bit-à-bit ; 15 zones présentes dans l'enum (test contrat).
## 4. Standard. pytest < 60 s, 6/6, mutation ≥ 85 %.

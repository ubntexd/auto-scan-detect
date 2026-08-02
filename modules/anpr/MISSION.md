# MISSION — anpr
> Gardien, v1.0 — vague 6. Plafond 3 tours.
> PÉRIMÈTRE : interface + stub + validation formats + harnais. Le vrai
> OCR attend les données terrain.
## 1. Objet
Interface ANPR §23. stdlib + numpy.
```python
class LecteurPlaque(Protocol):
    def lire(self, image: ndarray) -> LecturePlaque
LecturePlaque : texte|None, score ∈[0,1], bbox|None, format_reconnu
```
- Validation des formats (EXG-IDF-004) : plaques ivoiriennes
  (formats courants : « 1234 AB 01 », « AB 1234 CD ») + gabarits
  limitrophes (GH, BF, ML — regex configurables, table dans le code avec
  référence). valider_format(texte) → (bool, pays_probable).
- Cas particuliers EXG-IDF-020 : le résultat porte un champ statut
  (LISIBLE, ILLISIBLE, ABSENTE, MASQUEE, MULTIPLE, NON_CONFORME) ; le stub
  peut produire chacun.
- Clés d'association EXG-IDF-010/011/012 : score_association(plaque_avant,
  plaque_apres, signature_visuelle_similarite, correlation_ticket) →
  score combiné ∈[0,1] pondéré par config ; JAMAIS la plaque seule :
  test qui prouve qu'une plaque identique seule ne suffit pas au seuil.
- Correction manuelle (EXG-IDF-003) : corriger(lecture, nouvelle_valeur,
  utilisateur, motif, horodatage) → NOUVELLE LecturePlaque + enregistrement
  d'audit (ancienne, nouvelle, qui, quand, pourquoi) — immuable.
## 2. EXG : IDF-003, IDF-004, IDF-010, IDF-011, IDF-012, IDF-020. (6)
## 3. Oracle : formats valides/invalides par pays (table ≥ 20 cas) ;
plaque seule < seuil, plaque+ticket ≥ seuil ; correction trace complète ;
stub déterministe sur les 6 statuts.
## 4. Standard. pytest < 30 s, 6/6, mutation ≥ 85 %.

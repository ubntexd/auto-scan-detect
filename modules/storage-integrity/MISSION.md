# MISSION — storage-integrity
> Fiche du gardien. v1.0 — vague 4. Plafond 3 tours. NIVEAU 1 (intégrité probante).

## 1. Objet
Chaînage d'empreintes et scellement des dossiers (EXG-TRC-003/004/005,
EXG-INF-017, EXG-BDD-011/012). Python 3.12 stdlib (hashlib). Module PUR :
les octets entrent en paramètres, AUCUNE E/S fichier en production.
```python
empreinte_fichier(donnees: bytes) -> str                     # sha256 hex
verifier_fichier(donnees: bytes, empreinte_annoncee: str) -> bool
sceller_dossier(entrees: Sequence[EntreeDossier]) -> Sceau    # chaînage ordonné
verifier_dossier(entrees, sceau: Sceau) -> RapportVerification
journal_append(journal: JournalAudit, evenement) -> JournalAudit  # append-only
```
- `EntreeDossier` : (chemin_logique, sha256, taille, horodatage) — gelée.
- Chaînage : h₀=H(entrée₀), hᵢ=H(hᵢ₋₁‖H(entréeᵢ)) ; le Sceau porte
  l'empreinte finale + n + version_algo (EXG-TRC-003).
- `verifier_dossier` : localise PRÉCISÉMENT la première divergence
  (index + chemin) — c'est l'outil de contre-expertise EXG-TRC-005.
- `JournalAudit` : structure immuable, append retourne un NOUVEAU journal
  chaîné ; toute tentative de modification d'une entrée existante est
  détectable par vérification (EXG-TRC-004 en logique pure).
- Validation stricte : empreinte hors ^[a-f0-9]{64}$ → ValueError.

## 2. EXG assignées
EXG-TRC-003, -004, -005, EXG-INF-017 (divergence → signalée), EXG-BDD-011
(le scellement ne mute jamais les entrées), EXG-BDD-012 (parcours de
vérification périodique = verifier_dossier rejouable). (6)

## 3. Oracle
Altération d'UN octet d'UNE entrée → détectée à l'index exact ; permutation
de deux entrées → détectée ; entrée supprimée/ajoutée → détectée ; journal :
100 appends puis modification de l'entrée 50 → vérification échoue à 50 ;
vecteurs sha256 connus (chaîne vide, "abc") ; déterminisme total ;
insensibilité à la représentation (mêmes entrées → même sceau, deux runs).

## 4. Interdits / Acceptation
Standard. pytest < 30 s, 6/6 EXG, mutation ≥ 90 %.

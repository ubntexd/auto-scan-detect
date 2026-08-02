# MISSION — lighting-gateway
> Fiche du gardien. v1.0 — vague 4. Plafond 3 tours.
> PÉRIMÈTRE : interface + FAKE + contrat (matériel réel en P1).

## 1. Objet
Interface `LightingController` de contracts/interfaces/lighting-controller.md
+ fake. Python 3.12 stdlib, horloge logique.
```python
class LightingController(Protocol):
    def set_pattern(self, p: Pattern) -> PatternConfirmed
    def status(self) -> EtatPanneaux
```
- `Pattern` : modalite (Modalite du contrat), orientation (H/V) et
  index_phase (0–3) obligatoires si STRUCTUREE_*, periode_mm ≤ 40
  (EXG-ECL-020, validé), interdits sinon.
- AUCUNE acquisition en boucle ouverte : set_pattern ne retourne
  PatternConfirmed qu'après « stabilisation » simulée (durée logique
  configurable, ≤ 50 ms nominal — EXG-ECL-003) ; échec de confirmation
  injectable → PatternFault, JAMAIS de confirmation silencieusement fausse
  (EXG-DEV-022/ECL-004).
- `status` : par panneau — état, autodiagnostic (LED défaillantes
  injectables), compteur d'heures logique (EXG-ECL-007).
- Panneau en défaut → set_pattern des modalités qui en dépendent →
  PatternFault avec liste des modalités indisponibles (mode dégradé §25).
- Suite de contrat via fixture factory (rejouable contre le réel).

## 2. EXG assignées
EXG-ECL-003, EXG-ECL-004, EXG-ECL-007, EXG-ECL-020, EXG-DEV-022. (5)

## 3. Oracle
Séquence §21.1 complète (13 commutations) confirmée dans l'ordre ;
période 41 mm → ValueError ; STRUCTUREE sans index_phase → ValueError ;
défaut panneau latéral → RASANTE_GAUCHE en PatternFault mais DIFFUSE
possible ; échec de confirmation → aucune PatternConfirmed émise ;
compteur d'heures croît avec le temps logique ; déterminisme.

## 4. Interdits / Acceptation
Standard. pytest < 30 s, 5/5 EXG, mutation ≥ 85 %.

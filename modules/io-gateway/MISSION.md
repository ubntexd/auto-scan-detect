# MISSION — io-gateway

> Fiche du gardien des contrats. Version 1.0 — vague 2. Plafond 3 tours.

## 1. Objet

Implémenter l'interface `SiteIO` (voir `contracts/interfaces/site-io.md`)
et son **fake scriptable** — l'implémentation réelle (automate) viendra
avec le matériel. Python 3.12, stdlib uniquement. AUCUN temps réel : le
fake fonctionne en **horloge logique** (aucun sleep, aucun thread,
aucun time.time()).

```python
class SiteIO(Protocol):            # l'interface, dans src/io_gateway/interface.py
    def evenements(self) -> Iterator[EvenementSite]      # événements délivrés jusqu'à l'horloge courante
    def display(self, message: MessageAfficheur) -> None
    def barrier_request(self, action: ActionBarriere) -> ReponseAutomate
    def beep(self) -> None

class FakeSiteIO(SiteIO):          # le fake scriptable
    def __init__(self, scenario: Sequence[tuple[int, EvenementSite]])   # (t_ms, événement)
    def advance_to(self, t_ms: int) -> None
```

## 2. Contrat

- Événements (dataclasses gelées, horodatage logique t_ms) :
  VehicleApproaching, VehicleInZone, VehicleStopped(x_mm: float),
  VehicleLeft, SecondVehicleDetected, PersonInZone, AmbientLight(lux,
  contribution_pct), EmergencyStopActive(actif: bool), BarrierFault.
- `MessageAfficheur` : enum des messages EXG-CAP-015 (AVANCER, RALENTIR,
  STOP, MOTEUR_COUPE, SCAN_EN_COURS, AVANCER_VERS_LAVAGE,
  REPOSITIONNEMENT_DEMANDE) ; chaque valeur porte texte ET pictogramme —
  l'information n'est JAMAIS portée par la couleur seule (EXG-CAP-016).
- `barrier_request` passe par un automate simulé : le fake répond
  ACCEPTE/REFUSE/DEFAUT selon le scénario ; il n'existe AUCUNE méthode
  d'actionnement direct de la barrière (EXG-CAP-021).
- L'arrêt d'urgence est REMONTÉ, jamais commandé : l'API ne doit exposer
  AUCUNE méthode qui déclenche, acquitte ou neutralise l'AU (EXG-GEN-014,
  EXG-SEC-002) — vérifié par un test d'introspection de la surface d'API.
- Le fake journalise tout (événements délivrés, commandes reçues) dans un
  journal consultable par les tests.
- Injection de défauts scriptable : barrière en défaut, capteur muet,
  séquences des cas §50.6 (véhicule qui repart en plein scan, deux
  véhicules, personne dans la zone).

## 3. Exigences assignées

EXG-CAP-001 (approche), EXG-CAP-002 (présence + immobilité :
VehicleStopped suivi d'absence de mouvement jusqu'à t), EXG-CAP-003
(x_mm porté par VehicleStopped, champ précision), EXG-CAP-004 (second
véhicule), EXG-CAP-005 (personne dans la zone), EXG-CAP-015, EXG-CAP-016,
EXG-CAP-017, EXG-CAP-021. (9)

## 4. Oracle

1. Rejeu déterministe : le même scénario rejoué deux fois (deux instances)
   produit exactement le même journal.
2. Ordre garanti : advance_to(t) délivre tous les événements ≤ t, dans
   l'ordre du scénario, une seule fois chacun.
3. Scénario nominal complet (approche → zone → stop(x=+60) → scan →
   sortie) et 3 scénarios §50.6 (départ en plein scan, deux véhicules,
   personne en zone) rejoués et vérifiés au journal.
4. Test de surface : aucune méthode publique dont le nom évoque l'arrêt
   d'urgence en écriture ; barrier sans actionnement direct.
5. La suite de tests de contrat est écrite contre l'INTERFACE (fixture
   paramétrable par factory) pour être rejouable telle quelle contre
   l'implémentation réelle en P1.

## 5. Interdits

Rien hors modules/io-gateway/ ; stdlib seule ; aucun time/sleep/thread/
random non seedé ; contracts/ en lecture seule.

## 6. Acceptation

pytest vert < 30 s · 9/9 EXG marquées · mutation ≥ 85 % ·
src/io_gateway + tests + pyproject.toml (marqueur exigence).

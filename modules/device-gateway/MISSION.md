# MISSION — device-gateway
> Fiche du gardien. v1.0 — vague 4. Plafond 3 tours.
> PÉRIMÈTRE VAGUE 4 : interface + FAKE + suite de contrat. L'implémentation
> réelle ADB attend TP-01 (bloquant matériel) — NE PAS l'écrire.

## 1. Objet
Interface `CaptureDevice` de contracts/interfaces/capture-device.md +
FakeCaptureDevice. Python 3.12 stdlib. Horloge logique (aucun time/sleep).
```python
class CaptureDevice(Protocol):
    def arm(self) -> Ready
    def shoot(self, ordre: CaptureOrder) -> ShootAck
    def pull(self, image_id: str) -> FluxImage      # itérable de chunks bytes + sha256 terminal
    def telemetry(self) -> Telemetrie
```
- `CaptureOrder` : module optique, modalite, index_phase, ordre_sequence_id,
  exposition (temps_pose_s, iso, balance_blancs_k, distance_map_m) — types
  alignés sur contracts/schemas/image.schema.json.
- `shoot` refuse si non armé (CaptureRefused) ; latence simulée configurable,
  > 500 ms → champ alerte_latence sur l'ack (EXG-DEV-024).
- `arm` vérifie OIS=OFF simulé : le fake porte un état ois_actif injectable ;
  arm échoue si OIS actif (EXG-DEV-002).
- `pull` : flux par chunks, interruption injectable, REPRISE à l'offset
  (EXG-DEV-054/EXG-INF-016) ; sha256 calculé sur les octets réellement
  livrés ; corruption injectable (sha divergent, EXG-INF-017).
- Suppression du fichier côté terminal UNIQUEMENT via confirme_integrite(
  image_id) appelé par le serveur (EXG-INF-018) — avant : pull rejouable.
- `telemetry` : conforme telemetry.schema.json ; surchauffe injectable →
  arm refuse (EXG-DEV-044).
- Suite de contrat écrite contre l'INTERFACE (fixture factory, rejouable
  contre AdbCaptureDevice en P0/TP-01).

## 2. EXG assignées
EXG-DEV-002, EXG-DEV-024, EXG-DEV-044, EXG-DEV-054, EXG-INF-017,
EXG-INF-018, EXG-GEN-013 (abstraction : la suite de contrat ne référence
jamais le fake directement). (7)

## 3. Oracle
Séquence nominale arm→13 shoots→pulls complets, sha vérifiés ; interruption
à mi-flux puis reprise → octets identiques au fichier source ; corruption →
détectée ; pull après confirme_integrite → erreur claire ; OIS actif → arm
refuse ; surchauffe → retrait du cycle ; déterminisme du journal.

## 4. Interdits / Acceptation
Standard + INTERDIT d'écrire du code ADB réel. pytest < 30 s, 7/7 EXG,
mutation ≥ 85 %.

# MISSION — api
> Gardien, v1.0 — vague 5. Plafond 3 tours.
## 1. Objet
API REST §34 en FastAPI (pip install fastapi httpx pytest --break-system-packages).
Périmètre v1 : app factory + routes §34.1 sur DÉPÔTS EN MÉMOIRE injectables
(le vrai stockage viendra de storage-integrity/BDD en P3) + sécurité.
```python
creer_app(depots: Depots, config: ApiConfig) -> FastAPI
```
- Routes minimales : passages (POST/GET/GET id/close), scans (start/complete/
  retry/GET), inspections (GET/results/validate), anomalies (GET/status),
  devices (GET/health), system (health/state), wash (authorize/reject/status).
- Auth : clé API par en-tête X-Api-Key (config), rôles ANNEXE B simplifiés
  (operateur/controleur/admin/partenaire) — moindre privilège : chaque route
  déclare son rôle minimal ; 401 sans clé, 403 rôle insuffisant (EXG-API-010/011).
- EXG-API-013 : middleware de journalisation (appelant, ressource, action,
  résultat, horodatage injecté) vers un journal en mémoire consultable.
- EXG-API-014 : AUCUNE donnée personnelle en query string — les recherches
  par plaque passent en POST body ; test qui l'impose.
- EXG-API-001 : /api/v1 préfixé, OpenAPI générée testée non vide.
- EXG-API-002 : zéro appel réseau sortant (test d'introspection imports).
## 2. EXG : API-001, -002, -010, -011, -013, -014. (6)
## 3. Oracle : TestClient — nominal par route ; 401/403 systématiques ;
journal exact ; plaque en query → 422/400 ; OpenAPI valide ; rôles matrice.
## 4. Standard. pytest < 60 s, 6/6, mutation ≥ 85 %.

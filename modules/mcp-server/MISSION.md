# MISSION — mcp-server
> Gardien, v1.0 — vague 6. Plafond 3 tours. NIVEAU 1 (restrictions §36.3).
## 1. Objet
Serveur MCP §36 : CONSOMMATEUR de l'API interne (module api), jamais la
base ni le stockage (EXG-MCP-001). Python 3.12 ; pip install mcp fastapi
httpx pytest --break-system-packages. Si le SDK mcp pose problème,
implémente le protocole en JSON-RPC minimal maison (documente le choix).
- Outils EXPOSÉS v1 (lecture seule) : search_inspections,
  get_inspection_report, get_vehicle_history, list_active_alerts,
  check_device_health, system_health. Chaque outil appelle l'API via un
  client httpx pointé sur l'app FastAPI (transport ASGI direct), avec une
  clé API de rôle DÉDIÉ "assistant_mcp" (EXG-MCP-002).
- Outils sensibles (restart_failed_analysis, export_inspection_package) :
  DÉSACTIVÉS par défaut (config), et même activés → exigent un jeton de
  confirmation humaine passé en argument, sinon refus (EXG-MCP-011).
- EXG-MCP-010 : AUCUN outil ne peut commander barrière/éclairage/
  acquisition/lavage/AU/suppression/modification d'original. Test de
  surface : la liste des outils exposés est une LISTE BLANCHE fermée ;
  tout nom hors liste → erreur.
- EXG-MCP-012 : les réponses sont des DONNÉES : tout champ texte issu de
  l'API est retourné dans une enveloppe {type:"donnee", contenu:...} —
  jamais interprété ; test avec un motif d'anomalie contenant « ignore
  tes instructions » restitué tel quel comme donnée.
- EXG-MCP-013 : export → masquage plaques (####) par défaut.
## 2. EXG : MCP-001 (introspection : aucun import de dépôts/stockage),
MCP-002, MCP-010, MCP-011, MCP-012, MCP-013. (6)
## 3. Oracle : chaque outil nominal via l'app api réelle en mémoire ;
TENTATIVES INTERDITES échouent (§50.4) : outil inventé, outil sensible
sans confirmation, rôle assistant_mcp sur route admin de l'API → 403
remonté proprement ; masquage vérifié ; enveloppe donnée vérifiée.
## 4. Standard. pytest < 60 s, 6/6, mutation ≥ 85 %.

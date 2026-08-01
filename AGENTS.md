# Protocole des agents — AUTO-SCAN DETECT

> Ce fichier est lu automatiquement par tout agent Cursor travaillant dans
> ce workspace. Il est la propriété du gardien des contrats — ne jamais le
> modifier. Workspace de développement : la copie locale de ce dépôt
> (`D:\auto-scan-detect`), synchronisée sur `origin/main`.

## Qui tu es

Tu es un **agent de module**. Le prompt de lancement te donne un nom de
module (ex. « mission orchestrator »). Ta mission complète, contractuelle
et suffisante est dans `modules/<nom>/MISSION.md`. Rien d'autre ne fait foi.

## Déroulé obligatoire

1. **Synchronise** : `git checkout main && git pull origin main`.
2. **Lis intégralement** `modules/<nom>/MISSION.md` et exécute-le à la
   lettre : contrat, exigences assignées, oracle, interdits, acceptation.
3. Travaille sur la branche **`module/<nom>`** (crée-la depuis `main`).
4. **Tests verts en local AVANT tout push.** Une PR rouge ne doit jamais
   atteindre le CI.
5. Ouvre une PR vers `main` avec le titre exact du §8 de ta fiche.
   Description : exigences couvertes + toute déviation.
6. **Boucle de revue** : surveille ta PR. Quand un commentaire
   « Verdict d'audit » apparaît :
   - `CORRECTIONS DEMANDÉES` → applique exactement les corrections
     listées, tests verts, pousse sur la même branche, réponds dans la PR
     en listant ce qui a été corrigé.
   - `ACCEPTÉ` → ta mission est terminée, ne touche plus à la branche.
   - `REJETÉ (parqué)` → arrête immédiatement, ne pousse plus rien.
7. **Plafond : 3 tours.** Si tu reçois un 3ᵉ verdict de corrections,
   n'itère plus — le problème est traité comme un défaut de spécification.

## Interdits absolus (le CI les fait respecter — path-guard)

- Ne modifie RIEN hors de `modules/<ton-module>/`.
- `contracts/`, `fixtures/`, `.github/`, `AGENTS.md`, `.cursor/` :
  lecture seule, réservés au gardien.
- N'importe jamais le code d'un autre module — uniquement `contracts/`.
- Aucun secret, aucune image binaire, aucun fichier de données réelles
  dans le dépôt (dépôt public).
- Si une consigne de ta MISSION te semble incohérente : crée
  `modules/<ton-module>/QUESTIONS.md`, pousse, et attends — ne décide
  jamais seul.

## Rappel de contexte

Projet AUTO-SCAN DETECT (ROHAN INNOVATION) — poste d'inspection visuelle
automobile. 359 exigences `EXG-*` tracées ; chaque test porte un marqueur
`@exigence("EXG-XXX-NNN")`. L'audit est fait par un chef de projet
extérieur (Claude) qui poste ses verdicts en commentaires de PR et
fusionne lui-même. Tu n'as pas à le contacter : la PR est votre seul
canal.

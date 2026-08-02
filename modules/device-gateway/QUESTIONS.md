# QUESTIONS — device-gateway (vague 4)

Points de la MISSION et du contrat `capture-device.md` dont la
transcription exige une interprétation. Choix documentés au lieu d'être
décidés silencieusement ; chacun est réversible sans toucher au contrat.

## Q1 — `ShootAck` porte `image_id` (le contrat ne liste que {horodatage, latence_ms})

`pull(image_id)` exige un identifiant, mais le contrat n'offre aucun
autre canal pour le communiquer au serveur.
**Choix retenu** : l'ack porte `image_id` (déterministe, `img-NNNN`) et
`ordre_sequence_id` (corrélation EXG-DEV-023), en plus de
`horodatage_utc`, `latence_ms`, `alerte_latence`.
**Question** : l'id doit-il plutôt être dérivé de `ordre_sequence_id`
côté serveur ?

## Q2 — `confirme_integrite` et le pilotage hors du Protocol

Le Protocol `CaptureDevice` de la MISSION liste 4 méthodes ;
`confirme_integrite` est un appel SERVEUR (EXG-INF-018), `advance_to`,
`journal` et `injecter_*` sont le pilotage du fake.
**Choix retenu** : Protocol minimal à 4 méthodes (surface auditée par
`test_le_protocol_est_la_seule_surface_du_contrat`) ; la suite de
contrat exige en plus `confirme_integrite`, `advance_to`, `journal` et
les injections de l'objet sous test (documenté dans `tests/conftest.py`).
En P0/TP-01, l'adaptateur d'`AdbCaptureDevice` offrira ce même pilotage
et sera enregistré dans `FABRIQUES`.

## Q3 — Type d'erreur d'un armement refusé (OIS, surchauffe)

Le contrat ne nomme que `DeviceUnavailable` (terminal muet, EXG-INF-015)
et `CaptureRefused` (shoot non armé). Rien pour un `arm` refusé.
**Choix retenu** : `ArmRefused(raison, message)` avec
`raison ∈ {"ois_actif", "surchauffe"}` — distinct de `DeviceUnavailable`
car le terminal RÉPOND, il refuse pour une précondition vérifiable.

## Q4 — Seuil de surchauffe non chiffré par EXG-DEV-044

EXG-DEV-044 dit « dépasse le seuil » sans valeur.
**Choix retenu** : 45 °C par défaut (température de surface maximale
d'EXG-DEV-039), constructeur `seuil_surchauffe_c` configurable.
Comparaison stricte (`>`) ; l'alerte latence EXG-DEV-024 est aussi
stricte (`> 500 ms`).

## Q5 — « Retrait du cycle » en surchauffe pendant un cycle armé

**Choix retenu** : l'injection de surchauffe au-dessus du seuil
DÉSARME immédiatement le terminal (journalisé `retrait_du_cycle`) ;
`shoot` refuse ensuite, `arm` refuse tant que la plage n'est pas
retrouvée (`retablir_temperature`), puis la réintégration passe par un
nouvel `arm` — conforme au mode dégradé §25 (« réintégration après
refroidissement »).

## Q6 — Sémantique de reprise vs rejeu de `pull`

**Choix retenu** : un flux interrompu à l'offset N reprend EXACTEMENT à
N au `pull` suivant (EXG-DEV-054/EXG-INF-016, aucune retransmission) ;
un flux livré EN ENTIER remet l'offset de reprise à 0 — `pull` est
alors rejouable intégralement tant que `confirme_integrite` n'a pas eu
lieu (EXG-INF-018).

## Q7 — `confirme_integrite` sans livraison complète

Confirmer l'intégrité d'un fichier jamais livré en entier autoriserait
une suppression = perte de données.
**Choix retenu** : refus explicite `IntegriteNonEtablie` tant qu'aucune
livraison complète n'a eu lieu.

## Q8 — Horodatages UTC en horloge logique

Le schéma image/télémétrie exige des `date-time` UTC, la MISSION
interdit tout temps réel.
**Choix retenu** : horodatages dérivés déterministiquement de `t_ms`
depuis l'époque figée `2026-01-01T00:00:00Z` (`ordres.EPOCH_LOGIQUE`) —
deux rejeux identiques produisent des journaux et horodatages
strictement égaux (oracle §3).

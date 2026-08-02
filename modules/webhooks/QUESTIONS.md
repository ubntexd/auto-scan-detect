# QUESTIONS — module webhooks (vague 5)

Ambiguïtés rencontrées et décisions prises (jamais silencieuses).
Chaque décision est testée.

## Q1 — Quel « statut de livraison » le webhook porte-t-il ? [DÉCIDÉ]

EXG-RT-010 exige que chaque webhook « porte » un statut de livraison, mais
au moment de l'envoi la livraison n'est pas encore conclue.

**Décision** : le corps porte le statut de l'événement AU MOMENT DE L'ENVOI
(`EN_ATTENTE` pour la première tentative d'un cycle, `RETENTATIVE` pour les
suivantes) ; le statut final (`LIVRE`, `ECHEC_DEFINITIF`) est tenu côté
émetteur et consultable (`evenements()`, `journal()`). Testé :
test_webhook_porte_tous_les_champs_et_la_signature.

## Q2 — `webhook.failed` : webhook ou alerte interne ? [DÉCIDÉ]

La MISSION exige une « alerte webhook.failed » à l'échec définitif, mais
`webhook.failed` n'appartient pas au catalogue fermé §35.2 — et émettre un
webhook pour signaler l'échec des webhooks boucle sur le même transport en
panne.

**Décision** : `webhook.failed` est une ALERTE INTERNE consultable
(`Emetteur.alertes()`, constante `TYPE_ALERTE_ECHEC`), destinée au module
d'alerting amont, pas un type du catalogue. Testé :
test_max_atteint_echec_definitif_et_alerte_webhook_failed,
test_valeur_hors_catalogue_rejetee.

## Q3 — Sémantique du rejeu (EXG-RT-012) [DÉCIDÉ]

**Décision** : `rejouer(id)` conserve l'id, poursuit la numérotation des
tentatives (jamais de retour à 1 : l'historique reste lisible) et ouvre un
NOUVEAU cycle de retentatives (jusqu'à `max_tentatives`). Le rejeu est
refusé (`ErreurRejeuEnCours`) tant qu'une retentative est planifiée, pour
ne pas créer de livraison en doublon. Id inconnu → `ErreurEvenementInconnu`
avec message explicite. Testé : test_rejeu_conserve_id_et_incremente_la_tentative,
test_rejeu_apres_echec_definitif_ouvre_un_nouveau_cycle,
test_rejeu_refuse_pendant_une_retentative_planifiee,
test_rejeu_id_inconnu_erreur_claire.

## Q4 — Instants du backoff quand `tick` saute loin [DÉCIDÉ]

**Décision** : chaque tentative est exécutée et journalisée À SON INSTANT
EXACT d'échéance (`instant_ms` = échéance planifiée), même si `tick`
avance d'un coup au-delà de plusieurs échéances — le déterminisme de
l'oracle ne dépend pas de la granularité des ticks. Délai avant la
retentative k du cycle : `base_ms * facteur**(k-1)`, depuis l'instant de
l'échec précédent. Testé :
test_livraison_au_3e_essai_aux_instants_exacts_du_backoff,
test_tick_tardif_execute_les_retentatives_aux_instants_planifies.

## Q5 — Première tentative : immédiate ou au prochain tick ? [DÉCIDÉ]

**Décision** : `emettre` tente la livraison immédiatement, à l'instant
courant de l'horloge logique (t de l'émission = tentative 1) ; `date` de
l'événement est horodatée à ce même instant depuis `EPOCH_LOGIQUE`
(2026-01-01T00:00:00Z), comme dans les modules de la couche 1. Testé :
test_webhook_porte_tous_les_champs_et_la_signature.

## Q6 — Environnement d'exécution Python [DOCUMENTÉ]

Même situation que les vagues précédentes (verdict Q6) : la MISSION vise
Python 3.12, la CI locale fournit 3.11.15. Aucune fonctionnalité propre à
3.12 n'est utilisée ; `requires-python = ">=3.12"` est conservé.

## Q7 — Exception levée par le transport [DÉCIDÉ]

Le protocole `Transport` renvoie une `ReponseLivraison`, mais un transport
réel peut lever (réseau coupé).

**Décision** : toute exception du transport est capturée, journalisée
(`detail` = « exception transport: ... ») et comptée comme un échec de
tentative — jamais de perte silencieuse, jamais de crash de l'émetteur.
Testé : test_exception_transport_comptee_comme_echec_jamais_perdue.

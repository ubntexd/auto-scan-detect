# MISSION — webhooks
> Gardien, v1.0 — vague 5. Plafond 3 tours.
## 1. Objet
Livraison des webhooks §35.2 : stdlib pur, horloge logique, transport injecté.
```python
class Transport(Protocol):  def livrer(self, cible, corps, en_tetes) -> ReponseLivraison
Emetteur(transport, config, horloge).emettre(evenement) / tick(t_ms) / rejouer(evenement_id)
```
- Événement : id unique, type (catalogue §35.2 en enum), date, dossier_id,
  numero_tentative, statut livraison (EXG-RT-010).
- Signature HMAC-SHA256 du corps dans l'en-tête X-Autoscan-Signature,
  secret en config (EXG-RT-010) — vérifiable par le destinataire.
- Échec → retentatives à temporisation EXPONENTIELLE (config : base,
  facteur, max_tentatives) puis échec définitif + alerte webhook.failed
  (EXG-RT-011). Aucune perte silencieuse : file consultable.
- rejouer(id) : rejoue un événement déjà émis, nouvelle tentative numérotée
  (EXG-RT-012). Id inconnu → erreur claire.
## 2. EXG : RT-010, RT-011, RT-012. (3)
## 3. Oracle : fake transport scriptable (échecs N premiers appels) —
livraison au 3e essai aux instants exacts (backoff calculé) ; max atteint →
failed + alerte ; signature recalculée indépendamment dans le test ;
rejeu conserve l'id, incrémente la tentative ; déterminisme.
## 4. Standard. pytest < 30 s, 3/3, mutation ≥ 85 %.

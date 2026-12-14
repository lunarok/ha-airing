# Actions et événements

[English](../en/actions.md)

## `airing.get_journal`

Renvoie le journal (réponse uniquement).

| Champ | Valeurs |
|---|---|
| `period` | `today` (par défaut : depuis minuit ou la dernière remise à zéro), `yesterday`, `custom` |
| `start`, `end` | Pour `custom` (`end` vaut maintenant si absent) |
| `rooms` | Noms des pièces (par défaut : toutes) |

Réponse : `openings` (début, fin, durée, température et humidité absolue avant et après, humidité absolue extérieure, occasion, raisons, baisse, utile), `missed`, `active_opportunities`, et `summary` avec `text` (traduit, prêt à envoyer), `useful_count`, `other_count`, `other_minutes`, `missed_count` (y compris l'occasion en cours).

Exemple de bilan du soir :

```yaml
- action: airing.get_journal
  data:
    period: today
  response_variable: aeration
- action: notify.example_chat
  data:
    message: "{{ aeration.summary.text }}"
- action: airing.reset_journal
```

Une ouverture est **utile** si elle a saisi une occasion ou baissé l'humidité absolue d'au moins 0,5 g/m³.

## `airing.reset_journal`

Commence une nouvelle journée de journal : les compteurs « aujourd'hui » repartent de zéro. Les entrées passées sont gardées (les 200 dernières), sauf avec `all: true`.

## `airing.evaluate`

Réévalue toutes les pièces maintenant.

## Événements

| Événement | Données |
|---|---|
| `airing_opportunity_started` | `room_id`, `room`, `reasons`, `reason_text` |
| `airing_opportunity_ended` | `room_id`, `room`, `reasons`, `seized`, `missed`, `duration_min` |
| `airing_opening_closed` | l'entrée du journal : `room`, `start`, `end`, `duration_min`, valeurs avant et après, `drop`, `useful`… |

## Boutons des notifications

Les boutons **Ok** envoient `mobile_app_notification_action` avec `action: AIRING_OK_<id de la pièce>` (un par pièce, jusqu'à 3 pièces) ou `AIRING_OK_ALL` (4 pièces ou plus). Si vous notifiez par votre propre script, ajoutez `{{ actions }}` dans `data.actions` de l'application compagnon pour les obtenir.

# Actions et événements

[English](../en/actions.md)

## `airing.get_journal`

Renvoie le journal (réponse uniquement).

| Champ | Valeurs |
|---|---|
| `period` | `today` (par défaut : depuis minuit ou la dernière remise à zéro), `yesterday`, `custom` |
| `start`, `end` | Pour `custom` (`end` vaut maintenant si absent) |
| `rooms` | Noms des pièces (par défaut : toutes) |

Réponse : `openings` (début, fin, durée, température et humidité absolue avant et après, humidité absolue extérieure, occasion, raisons, baisse, utile ; pour une pièce avec CO2, `co2_before`, `co2_after`, `co2_drop` en ppm), `missed`, `active_opportunities`, et `summary` avec `text` (traduit, prêt à envoyer), `useful_count`, `other_count`, `other_minutes`, `missed_count` (y compris l'occasion en cours).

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

## `airing.open_windows`, `airing.close_windows`

Ouvrent ou ferment les fenêtres motorisées de pièces (`rooms` : noms des pièces, par défaut toutes celles qui ont des fenêtres motorisées, sauf celles en mode Désactivé). L'ouverture utilise la position d'ouverture de chaque pièce, ou `position` (1 à 100 %), et est refusée sous la pluie ou par vent fort. Fermer une pièce qui a ouvert seule met fin à son ouverture automatique.

```yaml
- action: airing.open_windows
  data:
    rooms: [Chambre]
    position: 40
```

## Événements

| Événement | Données |
|---|---|
| `airing_opportunity_started` | `room_id`, `room`, `reasons`, `reason_text` |
| `airing_opportunity_ended` | `room_id`, `room`, `reasons`, `seized`, `missed`, `duration_min` |
| `airing_opening_closed` | l'entrée du journal : `room`, `start`, `end`, `duration_min`, valeurs avant et après, `drop`, `temperature_drop`, `useful`, `automatic`… |
| `airing_windows_opened` | `room_id`, `room`, `windows`, `position`, `automatic` (`false` pour le bouton Ouvrir ou l'action ; `true` avec `reasons` quand la pièce a ouvert seule) |
| `airing_windows_closed` | `room_id`, `room`, `windows`, `reason` (`close_advice`, `max_duration`, `night`, `blocked`, `rain`, `wind`, `manual`, `disabled`, `heat_in`), `automatic` : la fin d'une ouverture automatique |
| `airing_window_forgotten` | `windows`, `new` (vide pour un rappel), `reasons`, `rain`, `cold`, `heat`, `outdoor` (°C), `indoor` (°C par fenêtre) |
| `airing_night_cooling_opened` | `windows`, `position`, `floor_temperature`, `outdoor_temperature` |
| `airing_night_cooling_closed` | `windows`, `reason` (`rain`, `wind`, `warm_outside`, `cool_enough`, `day`, `disabled`) |
| `airing_safety_closed` | `windows`, `reason` (`rain`, `wind`) |

## Boutons des notifications

Les boutons envoient `mobile_app_notification_action` avec :

| Action | Effet |
|---|---|
| `AIRING_OK_<id de la pièce>`, `AIRING_OK_ALL` | Faire taire la pièce (ou toutes) jusqu'à la fin de l'occasion |
| `AIRING_OPEN_<id de la pièce>`, `AIRING_OPEN_ALL` | Ouvrir les fenêtres motorisées (et faire taire la pièce) |
| `AIRING_CLOSE_<id de la pièce>`, `AIRING_CLOSE_ALL` | Fermer les fenêtres motorisées (aussi sur la notification d'une ouverture automatique) |
| `AIRING_HEAT_CLOSE` | Fermer les fenêtres motorisées qui font entrer la chaleur (notification des fenêtres oubliées) |

Un Ok par pièce jusqu'à 3 pièces, un seul Ok à partir de 4. Des boutons Ouvrir s'ajoutent pour les pièces à fenêtres motorisées ; au plus 3 boutons sont affichés, les boutons Ouvrir étant regroupés en premier. Si vous notifiez par votre propre script, ajoutez `{{ actions }}` dans `data.actions` de l'application compagnon pour les obtenir. Chaque personne reçoit une notification avec ses propres pièces : votre script est appelé une fois par groupe de personnes, avec `recipients`.

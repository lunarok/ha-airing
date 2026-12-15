# Entités

[English](../en/entities.md)

## Par pièce (un appareil par pièce, dans sa zone)

| Entité | Type | Remarques |
|---|---|---|
| Occasion d'aérer | `binary_sensor` | Attributs : `reasons` (`dry`, `cool`, `co2`), `reason_text` (« assécher (8,9 g/m³ contre 5,1 dehors) »), `since`, `acknowledged` (Ok appuyé). |
| Conseil | `sensor` (énuméré) | `open_to_dry`, `open_to_ventilate` (CO2), `open_to_cool`, `close`, `nothing` (traduits) ; `inconnu` quand les capteurs sont indisponibles. Attribut `close_reason` avec `close` : `rain`, `dried`, `humidity_back`, `dry_plateau`, `cooled`, `outdoor_warmer`, `cool_plateau`, `room_cold`, `too_long`, `co2_low`, `co2_plateau`. |
| Ouvert | `binary_sensor` (fenêtre) | Un des ouvrants de la pièce est ouvert. Attribut `since`. |
| Mode des fenêtres | `select` | Pièces à fenêtres motorisées : `notify`, `automatic`, `off` (traduits). Change le réglage de la pièce aussitôt. |
| Ouverture automatique | `binary_sensor` (fenêtre) | Pièces à fenêtres motorisées : allumé tant que la pièce garde des fenêtres qu'elle a ouvertes seule. Attributs `windows`, `position`, `since`, `reasons`, `closes_at`, `last_close_reason`. |
| Temps restant avant fermeture | `sensor`, min | Pièces à fenêtres motorisées : minutes avant que la durée maximale referme l'ouverture automatique. |
| Humidité absolue | `sensor`, g/m³ | Calculée (formule de Magnus) ou lue sur vos capteurs. |
| Excès d'humidité | `sensor`, g/m³ | Humidité absolue intérieure − extérieure. |
| Point de rosée | `sensor`, °C | Risque de condensation sur une paroi plus froide. |
| CO2 | `sensor`, ppm | Pièces avec capteurs de CO2 : la valeur la plus haute des capteurs de la pièce. |
| Ouvertures aujourd'hui, Ouvertures utiles aujourd'hui, Temps ouvert aujourd'hui, Occasions manquées aujourd'hui | `sensor` | Depuis minuit ou le dernier `airing.reset_journal`. Gardés dans les statistiques longues (`total_increasing`) : ouvertures utiles par semaine… |
| Dernière baisse d'humidité | `sensor`, g/m³ | Effet de la dernière aération (avant − après). |
| Suivi | `switch` | Éteint : ni occasion, ni proposition, ni journal pour la pièce. |

Une pièce **sans humidité** n'a ni Humidité absolue, ni Excès d'humidité, ni Point de rosée, ni Dernière baisse d'humidité, ni valeurs de confort.

### Valeurs de confort

Les valeurs de l'intégration Thermal Comfort, pour chaque pièce et pour l'extérieur (sur l'appareil maison). Les plus utiles sont **activées** ; les autres existent **désactivées**, à activer depuis les réglages de l'entité.

| Entité | Unité ou états | Activée |
|---|---|---|
| Ressenti du point de rosée | `dry` … `severely_high` (traduits) | oui |
| Point de givre | °C | oui |
| Risque de gel | `no_risk`, `unlikely`, `probable`, `high` (traduits) | oui |
| Indice de chaleur | °C | oui |
| Humidex, Ressenti humidex | indice, `comfortable` … `heat_stroke` | oui |
| Ressenti de contrainte relative | états, attribut `relative_strain_index` (26–35 °C) | non |
| Ressenti Scharlau d'été / d'hiver | états, attribut avec l'indice | non |
| Indice Summer Simmer, Ressenti Summer Simmer | °C, états | non |
| Température humide | °C | non |
| Indice et ressenti d'inconfort de Thom | °C, états | non |
| Rapport de mélange | g/kg | non |
| Enthalpie de l'air humide | kJ/kg | non |
| Déficit de pression de vapeur | kPa | non |

## Maison

| Entité | Type |
|---|---|
| Pluie | `binary_sensor` |
| Quelqu'un à la maison | `binary_sensor` (attribut `persons`) |
| Humidité absolue extérieure | `sensor`, g/m³ |
| Point de rosée et valeurs de confort extérieurs | `sensor` (voir plus haut) |
| Fenêtres oubliées | `binary_sensor` (problème) ; attributs `windows`, `reasons` (`rain`, `cold`, `heat`), `window_reasons` (raison par fenêtre) |
| Rafraîchissement de nuit | `switch` (éteint par défaut) |
| Signaler la chaleur qui entre | `switch` (allumé pour une nouvelle installation, éteint après une mise à jour depuis la 1.0) |
| Rafraîchissement de nuit en cours | `binary_sensor` ; attribut `windows` (celles qu'il a ouvertes) |
| Température intérieure du rafraîchissement | `sensor`, °C (moyenne de ses capteurs) |
| Suspendre les notifications | `switch` (vacances) |

# Entités

[English](../en/entities.md)

## Par pièce (un appareil par pièce, dans sa zone)

| Entité | Type | Remarques |
|---|---|---|
| Occasion d'aérer | `binary_sensor` | Attributs : `reasons` (`dry`, `cool`), `reason_text` (« assécher (8,9 g/m³ contre 5,1 dehors) »), `since`, `acknowledged` (Ok appuyé). |
| Conseil | `sensor` (énuméré) | `open_to_dry`, `open_to_cool`, `close`, `nothing` (traduits) ; `inconnu` quand les capteurs sont indisponibles. |
| Ouvert | `binary_sensor` (fenêtre) | Un des ouvrants de la pièce est ouvert. Attribut `since`. |
| Humidité absolue | `sensor`, g/m³ | Calculée (formule de Magnus) ou lue sur vos capteurs. |
| Excès d'humidité | `sensor`, g/m³ | Humidité absolue intérieure − extérieure. |
| Point de rosée | `sensor`, °C | Risque de condensation sur une paroi plus froide. |
| Ouvertures aujourd'hui, Ouvertures utiles aujourd'hui, Temps ouvert aujourd'hui, Occasions manquées aujourd'hui | `sensor` | Depuis minuit ou le dernier `airing.reset_journal`. |
| Dernière baisse d'humidité | `sensor`, g/m³ | Effet de la dernière aération (avant − après). |
| Suivi | `switch` | Éteint : ni occasion, ni proposition, ni journal pour la pièce. |

## Maison

| Entité | Type |
|---|---|
| Pluie | `binary_sensor` |
| Quelqu'un à la maison | `binary_sensor` (attribut `persons`) |
| Humidité absolue extérieure | `sensor`, g/m³ |
| Suspendre les notifications | `switch` (vacances) |

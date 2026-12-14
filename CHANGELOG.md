# Changelog

## v0.1.1 (2026-12-14)

### English

#### New

- None.

#### Fixes

- Release notes stop at a horizontal rule (`---`): a footer appended to the PR description no longer reaches the GitHub release or `CHANGELOG.md`.
- `CHANGELOG.md`: release headings are nested under the version heading; the v0.1.0 entry is cleaned.

#### Breaking changes

- None.

### Français

#### Nouveautés

- Aucune.

#### Corrections

- Les notes de version s'arrêtent à une ligne horizontale (`---`) : un pied de page ajouté à la description de la PR n'atteint plus la release GitHub ni le `CHANGELOG.md`.
- `CHANGELOG.md` : les titres de la release sont imbriqués sous celui de la version ; l'entrée v0.1.0 est nettoyée.

#### Changements cassants

- Aucun.

## v0.1.0 (2026-12-14)

### English

#### New

- Config flow: outdoor sensors, rain, people and home zone, night (time range or entity + values), notifications (companion app of the people at home, your own action with a data template, or a Home Assistant notification), dashboard link. Options flow for all settings and thresholds.
- Rooms as sub-entries: area, several temperature and humidity sensors per room (averaged, the others take over when one is unavailable), optional absolute humidity sensors, openings (`binary_sensor` or `cover`).
- Absolute humidity, humidity excess and dew point computed by the integration.
- Opportunities to dry (RH ≥ 60 % and excess ≥ 2 g/m³) and to cool (> 25 °C, outdoor 2 °C cooler), 15 min on / 5 min off, never at night or in the rain. Advice sensor and "you can close" notification.
- Proposal sent only to the people at home, held 10 min after someone comes home, cleared everywhere at 04:00. **Ok** buttons: one per room up to 3 rooms, a single Ok from 4 rooms; Ok silences the room for the whole airing window.
- Persistent journal (openings, missed opportunities), daily counters, `airing.get_journal` with a translated summary, `airing.reset_journal`, `airing.evaluate`, events, diagnostics, repairs.
- English and French translations and documentation, original icon.
- CI and automatic releases on merge.

### Français

#### Nouveautés

- Config flow : capteurs extérieurs, pluie, personnes et zone de la maison, nuit (plage horaire ou entité + valeurs), notifications (application compagnon des personnes présentes, votre propre action avec un modèle de données, ou notification Home Assistant), lien du tableau de bord. Options pour tous les réglages et seuils.
- Pièces en sous-entrées : zone, plusieurs capteurs de température et d'humidité par pièce (moyennés, les autres prennent le relais si l'un est indisponible), capteurs d'humidité absolue facultatifs, ouvrants (`binary_sensor` ou `cover`).
- Humidité absolue, excès d'humidité et point de rosée calculés par l'intégration.
- Occasions d'assécher (HR ≥ 60 % et excès ≥ 2 g/m³) et de rafraîchir (> 25 °C, extérieur 2 °C plus frais), 15 min pour déclarer / 5 min pour retirer, jamais la nuit ni sous la pluie. Capteur de conseil et notification « tu peux refermer ».
- Proposition envoyée uniquement aux personnes présentes, retenue 10 min après un retour, effacée partout à 4 h. Boutons **Ok** : un par pièce jusqu'à 3 pièces, un seul Ok à partir de 4 ; Ok fait taire la pièce pour toute la fenêtre d'aération.
- Journal persistant (ouvertures, occasions manquées), compteurs du jour, `airing.get_journal` avec bilan traduit, `airing.reset_journal`, `airing.evaluate`, événements, diagnostics, réparations.
- Traductions et documentation en français et en anglais, icône originale.
- CI et releases automatiques à la fusion.

# Changelog

## v0.2.1 (2026-12-14)

### English

#### New

- **"You can close" in every season.** The advice now follows the reason the window was opened for, after the minimum opening time:
  - opened to dry: excess below `close_excess_max` (1 g/m³) whatever the outdoor temperature, relative humidity back 5 points under the drying threshold, or absolute humidity that dropped less than `close_plateau` (0.2 g/m³) in 10 min;
  - opened to cool: room below the cooling threshold minus `close_cool_margin` (2 °C, so 23 °C), outdoor no longer cooler (indoor − `cooling_close_delta`), or temperature that dropped less than 0.2 °C in 10 min;
  - opened for both reasons: when both are done;
  - opened without an opportunity: excess below 1 g/m³, or, when it is cold outside (below `close_outdoor_max`), a room that lost more than 2 °C or fell under `comfort_min` (18 °C);
  - always in the rain.
- The notification says why ("air dried: 7.1 g/m³ vs 6.8 outside", "room cooled to 22.8 °C", "warmer outside than inside"), and the Advice sensor has a `close_reason` attribute (also in the diagnostics).
- New thresholds with defaults, no migration needed: `close_plateau`, `close_cool_margin`, `comfort_min`. `close_outdoor_max` now means "cold outside" for windows opened without an opportunity.

#### Fixes

- Room devices are looked up with `async_get_device_by_identifier` on Home Assistant 2026.8 and later: no more deprecation warning at startup (the old call stops working in 2027.8). Older versions keep working.
- CI also runs the tests on Python 3.14 with the newest Home Assistant, where any deprecated call fails the tests.

#### Breaking changes

- None. A window opened to dry on a warm day now gets "You can close", which was the missing behavior.

### Français

#### Nouveautés

- **« Tu peux refermer » en toute saison.** Le conseil suit la raison de l'ouverture, après le temps minimal d'ouverture :
  - ouverte pour assécher : excès sous `close_excess_max` (1 g/m³) quelle que soit la température extérieure, humidité relative revenue 5 points sous le seuil d'assèchement, ou humidité absolue qui a baissé de moins de `close_plateau` (0,2 g/m³) en 10 min ;
  - ouverte pour rafraîchir : pièce sous le seuil de rafraîchissement moins `close_cool_margin` (2 °C, donc 23 °C), dehors plus assez frais (dedans − `cooling_close_delta`), ou température qui a baissé de moins de 0,2 °C en 10 min ;
  - ouverte pour les deux : quand les deux sont atteints ;
  - ouverte sans occasion : excès sous 1 g/m³, ou, quand il fait froid dehors (sous `close_outdoor_max`), pièce qui a perdu plus de 2 °C ou qui passe sous `comfort_min` (18 °C) ;
  - toujours sous la pluie.
- La notification dit pourquoi (« air asséché : 7,1 g/m³ contre 6,8 dehors », « pièce rafraîchie à 22,8 °C », « dehors plus chaud que dedans »), et le capteur Conseil a un attribut `close_reason` (aussi dans les diagnostics).
- Nouveaux seuils avec valeurs par défaut, sans migration : `close_plateau`, `close_cool_margin`, `comfort_min`. `close_outdoor_max` signifie désormais « il fait froid dehors » pour les fenêtres ouvertes sans occasion.

#### Corrections

- Les appareils des pièces sont retrouvés avec `async_get_device_by_identifier` à partir de Home Assistant 2026.8 : plus d'avertissement de dépréciation au démarrage (l'ancien appel cessera de fonctionner en 2027.8). Les versions plus anciennes restent prises en charge.
- La CI lance aussi les tests en Python 3.14 avec le Home Assistant le plus récent, où tout appel déprécié fait échouer les tests.

#### Changements cassants

- Aucun. Une fenêtre ouverte pour assécher par temps chaud reçoit maintenant « Tu peux refermer », ce qui manquait.

## v0.2.0 (2026-12-14)

### English

#### New

- **Motorized windows**: a `cover` among a room's openings gets an **Open** button on the proposal and a **Close** button on "you can close". Open position per room (default 100 %). New actions `airing.open_windows` and `airing.close_windows`. Windows are never opened in the rain or strong wind.
- **People per room**: each room can have its own people (empty: the people of the settings), for example the living room for the whole family and a bedroom for its occupant. Each person gets one notification with their own rooms. People of a room with motorized windows are notified even away from home, to open or close from their phone.
- **Buttons**: one Ok per room up to 3 rooms, a single Ok from 4 rooms. Open buttons are added; as phones show 3 buttons at most, Open buttons are grouped first ("Open" for all), then Ok buttons.
- **Comfort values**: every value of the Thermal Comfort integration, per room and outdoors: dew point perception, frost point, frost risk, heat index, humidex and its perception (enabled), relative strain, summer and winter Scharlau, summer simmer, wet-bulb temperature, Thom's discomfort, humidity ratio, enthalpy, vapor pressure deficit (disabled by default).
- **Forgotten windows**: alert when a window is open in the rain (at once, or 2 min after opening it in the rain) or in the cold (30 min below 15 °C), reminder every hour, removed once closed. Room contact sensors plus "Other windows". `Forgotten windows` binary sensor.
- **Night cooling**: outside the day, opens the cooling windows to 25 % when the average indoor temperature is above 23 °C and outdoor cooler by 2 °C, without rain, gusts below 30 km/h. Closes only what it opened (rain, gusts above 40 km/h, outdoor no longer cooler, below 21 °C, daytime, switch off). Notifications on opening and closing. `Night cooling` switch (off by default), `Night cooling running` binary sensor, indoor average sensor. Remembered across restarts.
- **Rain and wind safety**: every open motorized window is closed in the rain or above 40 km/h, even one opened by hand; a window that does not close is not commanded again for 10 minutes. Nothing moves in the first 2 minutes after start.
- Wind gust sensors (km/h, m/s, mph, knots); day as a time range (08:00–20:00) or entity values.
- Events `airing_windows_opened`, `airing_window_forgotten`, `airing_night_cooling_opened`, `airing_night_cooling_closed`, `airing_safety_closed`.

#### Fixes

- A person who leaves home no longer keeps a proposal they can no longer act on.
- Diagnostics also redact the people of each room.

#### Breaking changes

- Notifications are sent per person: with an action (script), it is called once per group of people receiving the same rooms, with their `recipients`.
- A room whose openings include a `cover` now notifies its people even when they are away.

### Français

#### Nouveautés

- **Fenêtres motorisées** : une `cover` parmi les ouvrants d'une pièce ajoute un bouton **Ouvrir** à la proposition et un bouton **Fermer** à « tu peux refermer ». Position d'ouverture par pièce (100 % par défaut). Nouvelles actions `airing.open_windows` et `airing.close_windows`. Jamais d'ouverture sous la pluie ni par vent fort.
- **Personnes par pièce** : chaque pièce peut avoir ses propres personnes (vide : celles des réglages), par exemple le salon pour toute la famille et une chambre pour son occupant. Chacun reçoit une notification avec ses pièces. Les personnes d'une pièce à fenêtres motorisées sont prévenues même absentes, pour ouvrir ou fermer depuis leur téléphone.
- **Boutons** : un Ok par pièce jusqu'à 3 pièces, un seul Ok à partir de 4. Des boutons Ouvrir s'ajoutent ; un téléphone affichant au plus 3 boutons, les boutons Ouvrir sont d'abord regroupés (« Ouvrir » pour toutes), puis les boutons Ok.
- **Valeurs de confort** : toutes les valeurs de l'intégration Thermal Comfort, par pièce et dehors : ressenti du point de rosée, point de givre, risque de gel, indice de chaleur, humidex et son ressenti (activées), contrainte relative, Scharlau d'été et d'hiver, Summer Simmer, température humide, inconfort de Thom, rapport de mélange, enthalpie, déficit de pression de vapeur (désactivées par défaut).
- **Fenêtres oubliées** : alerte quand une fenêtre est ouverte sous la pluie (tout de suite, ou 2 min après l'avoir ouverte sous la pluie) ou dans le froid (30 min sous 15 °C), rappel toutes les heures, retirée une fois refermée. Capteurs d'ouverture des pièces plus « Autres fenêtres ». Capteur binaire `Fenêtres oubliées`.
- **Rafraîchissement de nuit** : hors journée, ouvre les fenêtres choisies à 25 % quand la moyenne intérieure dépasse 23 °C et que dehors est plus frais de 2 °C, sans pluie, rafales sous 30 km/h. Ne referme que ce qu'il a ouvert (pluie, rafales au-delà de 40 km/h, dehors plus assez frais, sous 21 °C, journée, interrupteur éteint). Notifications à l'ouverture et à la fermeture. Interrupteur `Rafraîchissement de nuit` (éteint par défaut), capteur binaire `en cours`, capteur de moyenne intérieure. Conservé après un redémarrage.
- **Sécurité pluie et vent** : toute fenêtre motorisée ouverte est refermée sous la pluie ou au-delà de 40 km/h, même ouverte à la main ; une fenêtre qui ne se ferme pas n'est pas recommandée pendant 10 minutes. Rien ne bouge pendant les 2 premières minutes après le démarrage.
- Capteurs de rafales (km/h, m/s, mph, nœuds) ; journée en plage horaire (08:00–20:00) ou valeurs d'entité.
- Événements `airing_windows_opened`, `airing_window_forgotten`, `airing_night_cooling_opened`, `airing_night_cooling_closed`, `airing_safety_closed`.

#### Corrections

- Une personne qui quitte la maison ne garde plus une proposition dont elle ne peut rien faire.
- Les diagnostics masquent aussi les personnes de chaque pièce.

#### Changements cassants

- Les notifications partent par personne : avec une action (script), elle est appelée une fois par groupe de personnes recevant les mêmes pièces, avec leurs `recipients`.
- Une pièce dont les ouvrants comptent une `cover` prévient désormais ses personnes même absentes.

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

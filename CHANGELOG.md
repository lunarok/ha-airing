# Changelog

## v1.1.0 (2026-12-15)

### English

#### New

- **Forgotten windows letting the heat in** (summer): a window open for 15 min while it is at least 1 °C warmer outside than inside, with more than 24 °C inside, is reported: "🌡️ It is 31.0 °C outside and 25.0 °C inside (Bedroom): close Bedroom window to keep the cool." Same recipients, tag and hourly reminder as the other forgotten windows; removed when the window is closed or once it is no longer warmer outside.
- Inside is the temperature of the window's room; for the other windows, new optional reference sensors, otherwise the mean of the rooms.
- Not reported when the room was opened to cool or to dry it (the "you can close" advice handles it), nor during the night cooling.
- **Motorized windows**: opened by hand, they get the notification with a **Close** button (`AIRING_HEAT_CLOSE`). Opened by a room in automatic mode to renew the air, the room closes them with the new cause `heat_in` and does not open them again for that while it is warmer outside. Windows of a room in mode Off are left alone.
- New **Report the heat coming in** switch, and new settings in Forgotten windows (delay, margin, summer comfort, indoor temperature of the other windows).
- **Cold, optional**: "also colder outside than inside by" (0 by default: unchanged).
- The `airing_window_forgotten` event gains `heat`, `outdoor` and `indoor`; the Forgotten windows sensor gains `window_reasons`; the card shows one chip per reason with its icon.

#### Fixes

- None.

#### Breaking changes

- None. After the update, the **Report the heat coming in** switch is **off** (entry migrated to version 1.3): nothing changes until you turn it on. It is on for a new installation. The cold case is unchanged.

### Français

#### Nouveautés

- **Fenêtres oubliées qui font entrer la chaleur** (été) : une fenêtre ouverte depuis 15 min alors qu'il fait au moins 1 °C de plus dehors que dedans, avec plus de 24 °C dedans, est signalée : « 🌡️ Il fait 31,0 °C dehors et 25,0 °C dedans (Chambre) : ferme Fenêtre chambre pour garder la fraîcheur. » Mêmes destinataires, même tag et même rappel toutes les heures que les autres fenêtres oubliées ; retirée quand la fenêtre est refermée ou dès qu'il ne fait plus plus chaud dehors.
- Dedans, c'est la température de la pièce de la fenêtre ; pour les autres fenêtres, de nouveaux capteurs de référence facultatifs, sinon la moyenne des pièces.
- Rien n'est signalé quand la pièce a été ouverte pour la rafraîchir ou l'assécher (le conseil « tu peux refermer » s'en charge), ni pendant le rafraîchissement de nuit.
- **Fenêtres motorisées** : ouvertes à la main, elles reçoivent la notification avec un bouton **Fermer** (`AIRING_HEAT_CLOSE`). Ouvertes par une pièce en mode automatique pour renouveler l'air, la pièce les referme avec la nouvelle cause `heat_in` et ne les rouvre pas pour ça tant qu'il fait plus chaud dehors. Les fenêtres d'une pièce en mode Désactivé sont laissées tranquilles.
- Nouvel interrupteur **Signaler la chaleur qui entre**, et nouveaux réglages dans Fenêtres oubliées (délai, écart, confort d'été, température intérieure des autres fenêtres).
- **Froid, facultatif** : « aussi plus froid dehors que dedans de » (0 par défaut : inchangé).
- L'événement `airing_window_forgotten` gagne `heat`, `outdoor` et `indoor` ; le capteur Fenêtres oubliées gagne `window_reasons` ; la carte affiche une puce par raison avec son icône.

#### Corrections

- Aucune.

#### Changements cassants

- Aucun. Après la mise à jour, l'interrupteur **Signaler la chaleur qui entre** est **éteint** (entrée migrée en version 1.3) : rien ne change tant que vous ne l'allumez pas. Il est allumé pour une nouvelle installation. Le cas du froid est inchangé.

## v1.0.1 (2026-12-14)

### English

#### New

- Tests now fail when Airing uses a deprecated Home Assistant name. Home Assistant only logs these, so the previous check did not see them.

#### Fixes

- The CO2 sensor no longer uses the deprecated constant `CONCENTRATION_PARTS_PER_MILLION`, which Home Assistant 2027.8 removes. Airing uses `UnitOfRatio.PARTS_PER_MILLION` and keeps working on older versions.

#### Breaking changes

- None. The unit stays "ppm"; minimum Home Assistant version unchanged (2025.10).

### Français

#### Nouveautés

- Les tests échouent désormais si Airing utilise un nom déprécié de Home Assistant. Home Assistant se contente de les journaliser, la vérification précédente ne les voyait donc pas.

#### Corrections

- Le capteur CO2 n'utilise plus la constante dépréciée `CONCENTRATION_PARTS_PER_MILLION`, supprimée dans Home Assistant 2027.8. Airing utilise `UnitOfRatio.PARTS_PER_MILLION` et reste compatible avec les versions plus anciennes.

#### Changements cassants

- Aucun. L'unité reste « ppm » ; version minimale de Home Assistant inchangée (2025.10).

## v1.0.0 (2026-12-14)

### English

#### New

- **Airing 1.0.0**: first stable release (CO2 support shipped in 0.5.0).
- **Stale air at night, in automatic mode**: a room in automatic mode with "Also open at night" and "Renew the air" ticked now also opens for CO2 at night, **without any notification** (neither the opening nor the closing). Rooms in Notify mode still never propose at night. The rain and wind safety still applies.
- The "Also open at night" setting is renamed "Also open at night (cool, renew the air)".

#### Fixes

- None.

#### Breaking changes

- None. Rooms without CO2, or without "Renew the air" ticked, behave as in 0.5.0.

### Français

#### Nouveautés

- **Airing 1.0.0** : première version stable (le CO2 est arrivé en 0.5.0).
- **Air confiné la nuit, en mode automatique** : une pièce en mode automatique avec « Ouvrir aussi la nuit » et « Renouveler l'air » cochés ouvre aussi pour le CO2 la nuit, **sans aucune notification** (ni à l'ouverture ni à la fermeture). Les pièces en mode Notification ne proposent toujours rien la nuit. La sécurité pluie et vent s'applique toujours.
- Le réglage « Ouvrir aussi la nuit » devient « Ouvrir aussi la nuit (rafraîchir, renouveler l'air) ».

#### Corrections

- Aucune.

#### Changements cassants

- Aucun. Les pièces sans CO2, ou sans « Renouveler l'air » coché, se comportent comme en 0.5.0.

## v0.5.0 (2026-12-14)

### English

#### New

- **Optional CO2 sensors per room** (`carbon_dioxide` device class, ppm). With several sensors, the highest value counts. A **CO2** sensor is added to the room device.
- New airing reason **renew the air** (`co2`): an opportunity when CO2 reaches **1000 ppm**, whatever the outdoor humidity or temperature. Rain, night, delays, Ok and the room's people apply as for the other reasons; in the cold the proposal says 5 to 10 min and the cold maximum opening time applies.
- New advice `open_to_ventilate` ("Open to renew the air"); drying wins when both apply.
- **You can close** for an airing for stale air: CO2 below **800 ppm** (`co2_low`), CO2 no longer dropping (< 30 ppm in 10 min, `co2_plateau`), room getting cold while it is cold outside (`room_cold`), or the maximum opening time.
- An opening is also **useful** when it lowered CO2 by 200 ppm. Journal entries and the `airing_opening_closed` event of rooms with CO2 add `co2_before`, `co2_after`, `co2_drop`; the summary shows "CO2 1450 → 720 ppm".
- **Automatic mode**: "Renew the air" can be ticked in "Open automatically to" (opens at the open position). Never at night for CO2; the rain and wind safety still applies.
- Three new thresholds: *Renew the air: CO2 from* (1000 ppm), *Close: CO2 below* (800 ppm, must be lower), *Useful opening: CO2 drop of* (200 ppm).
- Lovelace card: CO2 value on the tile and the new advice. Diagnostics include the CO2 reading.

#### Fixes

- None.

#### Breaking changes

- None. Rooms without a CO2 sensor behave exactly as in 0.4 (same journal entries, same entities). An existing automatic room does not get "Renew the air" ticked by itself.

### Français

#### Nouveautés

- **Capteurs de CO2 facultatifs par pièce** (classe `carbon_dioxide`, ppm). Avec plusieurs capteurs, la valeur la plus haute compte. Un capteur **CO2** est ajouté à l'appareil de la pièce.
- Nouvelle raison d'aérer **renouveler l'air** (`co2`) : une occasion quand le CO2 atteint **1000 ppm**, quelles que soient l'humidité et la température extérieures. La pluie, la nuit, les délais, Ok et les personnes de la pièce s'appliquent comme pour les autres raisons ; par temps froid, la proposition dit 5 à 10 min et la durée maximale par temps froid s'applique.
- Nouveau conseil `open_to_ventilate` (« Ouvrir pour renouveler l'air ») ; assécher l'emporte quand les deux s'appliquent.
- **Tu peux refermer** pour une aération pour air confiné : CO2 sous **800 ppm** (`co2_low`), CO2 qui ne baisse plus (< 30 ppm en 10 min, `co2_plateau`), pièce qui se refroidit quand il fait froid dehors (`room_cold`), ou durée maximale d'ouverture.
- Une ouverture est aussi **utile** si elle a baissé le CO2 de 200 ppm. Les entrées du journal et l'événement `airing_opening_closed` des pièces avec CO2 ajoutent `co2_before`, `co2_after`, `co2_drop` ; le résumé affiche « CO2 1450 → 720 ppm ».
- **Mode automatique** : « Renouveler l'air » peut être coché dans « Ouvrir automatiquement pour » (ouverture à la position d'ouverture). Jamais la nuit pour le CO2 ; la sécurité pluie et vent s'applique toujours.
- Trois nouveaux seuils : *Renouveler l'air : CO2 à partir de* (1000 ppm), *Refermer : CO2 sous* (800 ppm, doit être inférieur), *Ouverture utile : baisse du CO2 de* (200 ppm).
- Carte Lovelace : valeur de CO2 sur la tuile et nouveau conseil. Les diagnostics incluent la mesure de CO2.

#### Corrections

- Aucune.

#### Changements cassants

- Aucun. Une pièce sans capteur de CO2 se comporte exactement comme en 0.4 (mêmes entrées de journal, mêmes entités). Une pièce déjà en automatique ne se voit pas cocher « Renouveler l'air » d'office.

## v0.4.0 (2026-12-14)

### English

#### New

- **Lovelace card** `custom:airing-card`, loaded automatically by the integration (versioned static path, no Lovelace resource to add), listed in "Add card", with a visual editor, in English and French.
- One tile per room: open/closed and since when, colored advice with its reason and values, temperature, humidity, absolute humidity inside and outside, excess. A room without a humidity sensor shows its temperature only.
- Rooms with motorized windows: window mode selector (Notify, Automatic, Off); during an automatic opening, its position, reason and planned closing time; **Ok**, **Open** and **Close** buttons like on the notifications (Open is refused in the rain or strong wind).
- House banner: outdoor temperature, rain, gusts, night, someone home, forgotten windows, night cooling, and the night cooling and notification switches.
- Today's journal: a timeline per room (openings, automatic openings striped, current opportunity, missed opportunities), a one-line summary and the last openings with their effect.
- Options: `entry`, `title`, `rooms` (list and order), `show_house`, `show_journal`, `compact`. Documentation: `docs/en/card.md`.
- Websocket commands for the card: `airing/subscribe`, `airing/card_data`, `airing/room_action`, `airing/set_window_mode`.

#### Fixes

- None.

#### Breaking changes

- None.

### Français

#### Nouveautés

- **Carte Lovelace** `custom:airing-card`, chargée automatiquement par l'intégration (chemin statique versionné, aucune ressource Lovelace à ajouter), présente dans « Ajouter une carte », avec un éditeur visuel, en français et en anglais.
- Une tuile par pièce : ouverte ou fermée et depuis quand, conseil en couleur avec sa raison et ses valeurs, température, humidité, humidité absolue dedans et dehors, excès. Une pièce sans capteur d'humidité n'affiche que sa température.
- Pièces à fenêtres motorisées : sélecteur de mode (Notification, Automatique, Désactivé) ; pendant une ouverture automatique, sa position, sa raison et l'heure de fermeture prévue ; boutons **Ok**, **Ouvrir** et **Fermer** comme sur les notifications (Ouvrir est refusé sous la pluie ou par vent fort).
- Bandeau maison : température extérieure, pluie, rafales, nuit, présence, fenêtres oubliées, rafraîchissement de nuit, et les interrupteurs du rafraîchissement de nuit et des notifications.
- Journal du jour : une frise par pièce (ouvertures, ouvertures automatiques rayées, occasion en cours, occasions manquées), un bilan en une ligne et les dernières ouvertures avec leur effet.
- Options : `entry`, `title`, `rooms` (liste et ordre), `show_house`, `show_journal`, `compact`. Documentation : `docs/fr/card.md`.
- Commandes websocket pour la carte : `airing/subscribe`, `airing/card_data`, `airing/room_action`, `airing/set_window_mode`.

#### Corrections

- Aucune.

#### Changements cassants

- Aucun.

## v0.3.0 (2026-12-14)

### English

#### New

- **Automatic motorized windows, per room.** A room with motorized windows gets a second settings step, **Motorized windows**:
  - mode **Notify** (Open button, as in 0.2, the default), **Automatic** (the room opens and closes them by itself) or **Off** (the room never moves them); also a **Window mode** select on the room device, applied at once;
  - windows to drive, open position (slider), optional position to dry and to cool (the larger one with both reasons), reasons allowed (dry, cool), conditions that prevent opening (an alarm panel blocks unless disarmed, other entities when on, or the blocking states you give; unavailable blocks), also open at night to cool, notify automatic openings.
  - Opens when the room's opportunity starts, without rain (house or room), gusts below `gust_open_max`, blocking condition or night, and only the windows that are closed.
  - **Closes only what it opened**, at the first of: "you can close", maximum opening time, night, blocking condition, rain or wind, room no longer tracked, mode changed. Then 30 min without reopening.
  - **Manual takeover**: a window moved more than 5 % away from the commanded position, or closed by hand, is let go. What was opened survives restarts. Nothing moves in the first 2 minutes.
  - **Night cooling**: a window belongs to whoever opened it; the night cooling never closes nor lowers a window opened by a room, and a room never takes a window the night cooling opened. No "you can close" for windows the integration closes itself.
  - Notifications: no proposal for an automatic room, an information instead ("🤖 Bedroom: Roof window opened to 40 % to dry (…)" with a **Close** button, then "🪟 … closed (air dried: …)"), one per room, replaced.
  - New entities per room with motorized windows: **Window mode** (`select`), **Automatic opening** (`binary_sensor`: `windows`, `position`, `since`, `reasons`, `closes_at`, `last_close_reason`), **Time before closing** (`sensor`, min).
  - Event `airing_windows_opened` gets `automatic` (and `reasons`); new event `airing_windows_closed` (`room`, `windows`, `reason`: `close_advice`, `max_duration`, `night`, `blocked`, `rain`, `wind`, `manual`, `disabled`). The journal marks automatic openings and the summary says "Including 2 automatic opening(s)".
- **Rooms without a hygrometer.** Humidity sensors are optional: such a room can only be cooled (advice `open_to_cool`, `close`, `nothing`), its humidity and comfort entities are not created (removed when humidity is taken away), and an opening is useful when it lowered the temperature by `useful_temperature_drop` (0.5 °C, new threshold).
- **Maximum opening time** per room (30 min, 10 min below the short airing threshold, `0` = no limit): "you can close (open for 30 min)" in every mode, and the limit of automatic openings. New close reason `too_long`.
- **Rain sensors of a room** (for example a roof window's), added to the house rain for that room: no opportunity, its windows are closed.
- **Notify even away from home** per room (before: implicit for rooms with motorized windows), useful for a utility room.
- `airing.open_windows` takes an optional `position` (1–100 %).
- Repairs when a blocking condition does not exist, or when an automatic room has no motorized window available. Diagnostics show each room's window mode, what it opened, who owns each window (room or night cooling) and the last close reason.
- Daily counters are `total_increasing`, so the long-term statistics count them (useful openings per week…).
- Documentation: rooms with temperature only, a full "room under the roof in automatic" example, "Night cooling or a room in automatic?".

#### Fixes

- The night cooling no longer gets a "you can close" for the room windows it opened.

#### Breaking changes

- None for existing rooms: the 1.1 → 1.2 migration sets them to **Notify** and keeps "notify even away" on for rooms with motorized windows; unique ids are unchanged.
- New default: a window open longer than 30 min (10 min in the cold) gets a "you can close (open for N min)" reminder. Set the room's maximum opening time to 0 to keep the old behavior.
- A **new** room with motorized windows is no longer notified away from home unless "Notify even away from home" is ticked.

### Français

#### Nouveautés

- **Fenêtres motorisées automatiques, par pièce.** Une pièce à fenêtres motorisées a une seconde étape de réglages, **Fenêtres motorisées** :
  - mode **Notification** (bouton Ouvrir, comme en 0.2, par défaut), **Automatique** (la pièce les ouvre et les referme seule) ou **Désactivé** (la pièce ne les commande jamais) ; aussi un sélecteur **Mode des fenêtres** sur l'appareil de la pièce, appliqué aussitôt ;
  - fenêtres à piloter, position d'ouverture (curseur), position facultative pour assécher et pour rafraîchir (la plus grande avec les deux raisons), raisons autorisées (assécher, rafraîchir), conditions qui empêchent d'ouvrir (une alarme bloque sauf désarmée, les autres entités quand elles sont allumées, ou les états bloquants indiqués ; indisponible bloque), ouvrir aussi la nuit pour rafraîchir, prévenir des ouvertures automatiques.
  - Ouvre quand l'occasion de la pièce commence, sans pluie (maison ou pièce), avec des rafales sous `gust_open_max`, sans condition bloquante ni nuit, et seulement les fenêtres fermées.
  - **Ne referme que ce qu'elle a ouvert**, au premier de ces cas : « tu peux refermer », durée maximale, nuit, condition bloquante, pluie ou vent, suivi de la pièce coupé, mode changé. Puis 30 min sans rouvrir.
  - **Reprise en main** : une fenêtre déplacée de plus de 5 % par rapport à la position commandée, ou refermée à la main, est laissée. Ce qui a été ouvert survit aux redémarrages. Rien ne bouge les 2 premières minutes.
  - **Rafraîchissement de nuit** : une fenêtre appartient à celui qui l'a ouverte ; le rafraîchissement de nuit ne referme ni ne baisse une fenêtre ouverte par une pièce, et une pièce ne prend jamais une fenêtre ouverte par le rafraîchissement de nuit. Pas de « tu peux refermer » pour les fenêtres que l'intégration referme elle-même.
  - Notifications : pas de proposition pour une pièce automatique, une information à la place (« 🤖 Chambre : Fenêtre de toit ouverte(s) à 40 % pour assécher (…) » avec un bouton **Fermer**, puis « 🪟 … refermée(s) (air asséché : …) »), une par pièce, remplacée.
  - Nouvelles entités par pièce à fenêtres motorisées : **Mode des fenêtres** (`select`), **Ouverture automatique** (`binary_sensor` : `windows`, `position`, `since`, `reasons`, `closes_at`, `last_close_reason`), **Temps restant avant fermeture** (`sensor`, min).
  - L'événement `airing_windows_opened` reçoit `automatic` (et `reasons`) ; nouvel événement `airing_windows_closed` (`room`, `windows`, `reason` : `close_advice`, `max_duration`, `night`, `blocked`, `rain`, `wind`, `manual`, `disabled`). Le journal marque les ouvertures automatiques et le bilan dit « Dont 2 ouverture(s) automatique(s) ».
- **Pièces sans hygromètre.** Les capteurs d'humidité sont facultatifs : une telle pièce ne peut qu'être rafraîchie (conseil `open_to_cool`, `close`, `nothing`), ses entités d'humidité et de confort ne sont pas créées (retirées quand on enlève l'humidité), et une ouverture est utile si elle a baissé la température de `useful_temperature_drop` (0,5 °C, nouveau seuil).
- **Durée maximale d'ouverture** par pièce (30 min, 10 min sous le seuil d'aération courte, `0` = pas de limite) : « tu peux refermer (ouverte depuis 30 min) » quel que soit le mode, et limite des ouvertures automatiques. Nouvelle raison de fermeture `too_long`.
- **Capteurs de pluie d'une pièce** (par exemple celui d'une fenêtre de toit), ajoutés à la pluie de la maison pour cette pièce : pas d'occasion, ses fenêtres sont refermées.
- **Prévenir même hors de la maison** par pièce (avant : implicite pour les pièces à fenêtres motorisées), utile pour une pièce technique.
- `airing.open_windows` accepte une `position` facultative (1 à 100 %).
- Réparations quand une condition bloquante n'existe pas, ou quand une pièce automatique n'a aucune fenêtre motorisée disponible. Les diagnostics montrent, par pièce, le mode des fenêtres, ce qu'elle a ouvert, à qui appartient chaque fenêtre (pièce ou rafraîchissement de nuit) et la dernière raison de fermeture.
- Les compteurs du jour sont en `total_increasing` : les statistiques longues les comptent (ouvertures utiles par semaine…).
- Documentation : pièces à température seule, exemple complet « pièce sous les toits en automatique », « Rafraîchissement de nuit ou pièce en automatique ? ».

#### Corrections

- Le rafraîchissement de nuit ne déclenche plus de « tu peux refermer » pour les fenêtres de pièce qu'il a ouvertes.

#### Changements cassants

- Aucun pour les pièces existantes : la migration 1.1 → 1.2 les met en **Notification** et garde « prévenir même hors de la maison » pour les pièces à fenêtres motorisées ; `unique_id` inchangés.
- Nouveau comportement par défaut : une fenêtre ouverte plus de 30 min (10 min par temps froid) reçoit un rappel « tu peux refermer (ouverte depuis N min) ». Mettre la durée maximale de la pièce à 0 pour garder l'ancien comportement.
- Une **nouvelle** pièce à fenêtres motorisées n'est plus prévenue hors de la maison sauf si « Prévenir même hors de la maison » est coché.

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

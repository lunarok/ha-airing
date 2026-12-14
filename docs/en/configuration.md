# Configuration

[Français](../fr/configuration.md)

Everything is done from the UI. There is a single Airing entry; rooms are added to it as **Room** sub-entries.

## 1. Outdoor and presence

| Field | Meaning |
|---|---|
| Outdoor temperature | One or more sensors. The average of the available ones is used. |
| Outdoor humidity | Relative humidity, one or more sensors. |
| Outdoor absolute humidity | Optional: existing sensors in g/m³, used instead of the computation. |
| Rain sensors | `binary_sensor`s; it rains when any is on. No opportunity in the rain. |
| People | `person` entities that receive the notifications **when they are at home**. Empty: everyone in the zone. |
| Home zone | Someone is at home when a person is in this zone (default `zone.home`). |

## 2. Night

No opportunity at night. Choose:

- **A time range** (default 22:00 → 07:00), or
- **The state of an entity** (`input_select`, `select`, `sensor`, `input_text`) and the values that mean night, for example a "time of day" selector whose `Night` option means night.

## 3. Notifications

| Send with | What happens |
|---|---|
| Companion app of the people at home | Each person's phones (`notify.mobile_app_*`, found from the person's device trackers). Notifications carry **Ok** buttons. If nobody can be reached on a phone, a Home Assistant notification is created instead. |
| An action (script) | Your action is called with the variables `title`, `message`, `tag`, `link`, `clear` (true to remove the notification), `actions` (the Ok buttons, in the companion app format), `recipients` (people at home) and `notify_services`. |
| Home Assistant notification | A persistent notification. |

**Action data** maps these variables to your script's fields. Example for a script that takes `titre`, `message`, `tag`, `lien`, `effacer`:

```yaml
titre: "{{ title }}"
message: "{{ message }}"
tag: "{{ tag }}"
lien: "{{ link }}"
effacer: "{{ clear }}"
boutons: "{{ actions }}"
```

Leave it empty to receive the variables as they are.

**Dashboard link**: opened when tapping the notification (for example `/lovelace/airing`).

## 4. Rooms

On the integration page, **Add a room**:

| Field | Meaning |
|---|---|
| Name | Shown in notifications and in the journal. |
| Area | The room's device is placed in this area. |
| Temperature sensors | One or more. **Averaged**; when one is unavailable, the others are used. |
| Humidity sensors | Relative humidity, one or more, same rule. |
| Absolute humidity sensors | Optional, used instead of the computation. |
| Windows and doors | Contact sensors (`on` = open) or `cover`s (open when open or position > 0). The room is open when any is open. |

A room becomes **unknown** (no opportunity, no advice) when no temperature or humidity value is available.

## 5. Settings (options)

Settings → Devices & services → Airing → **Configure**: outdoor and presence, night, notifications, and **thresholds**:

| Threshold | Default |
|---|---|
| Cool: indoor above | 25 °C |
| Cool: outdoor cooler by at least | 2 °C |
| Dry: relative humidity from | 60 % |
| Dry: humidity excess from | 2 g/m³ |
| Close: excess below / outdoor below | 1 g/m³ / 18 °C |
| Close: open for at least | 5 min |
| Delay before an opportunity / before ending it | 15 min / 5 min |
| Missed opportunity from | 15 min |
| Useful opening: drop of | 0.5 g/m³ |
| Short airing below (5–10 min instead of 15–30 min) | 10 °C |
| Delay after coming home | 10 min |
| Clear notifications at | 04:00 |

## How it decides

- **Dry**: indoor relative humidity ≥ 60 % **and** excess (indoor − outdoor absolute humidity) ≥ 2 g/m³.
- **Cool**: indoor > 25 °C **and** outdoor ≤ indoor − 2 °C.
- Conditions must hold 15 min, with everything closed, outside the night and the rain, for the opportunity to start. It ends 5 min after they are gone, immediately at night, in the rain or when the room is opened (then it is "seized").
- The **proposal** groups all rooms with an opportunity and is sent to the people at home. Up to 3 rooms, one **Ok** button per room; from 4 rooms, a single **Ok** for all. **Ok** silences that room until its opportunity ends.
- Nobody at home: nothing is sent; the proposal goes out 10 min after someone comes home.
- **You can close**: an open room with an excess below 1 g/m³ while it is below 18 °C outside, open for 5 min (or when it rains).
- Every day at 04:00, the notifications of the day before are removed everywhere.

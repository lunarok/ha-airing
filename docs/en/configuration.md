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
| People | `person` entities that receive the notifications **when they are at home**. Empty: everyone. A room can have its own people (see Rooms). |
| Home zone | Someone is at home when a person is in this zone (default `zone.home`). |
| Wind gust sensors | Optional. The strongest one counts (km/h, m/s, mph or knots). Used by the night cooling and the wind safety. |

Tip: add the rain sensors of your roof windows to the rain sensors: it then rains when any of them sees rain.

## 2. Night

No opportunity at night. Choose:

- **A time range** (default 22:00 → 07:00), or
- **The state of an entity** (`input_select`, `select`, `sensor`, `input_text`) and the values that mean night, for example a "time of day" selector whose `Night` option means night.

The **day** is used by the night cooling, which only runs outside the day (evening, night and morning): a time range (default 08:00 → 20:00), or the entity's values that mean daytime (empty: daytime is when it is not night).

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
| Windows and doors | Contact sensors (`on` = open) or **motorized windows** (`cover`, open when open or position > 0). The room is open when any is open. |
| Open position | Position of the motorized windows when **Open** is pressed (default 100 %). |
| People | Who receives this room's notifications. Empty: the people of the settings. Example: the living room for the whole family, a bedroom for its occupant only. |

**Motorized windows** add buttons to the notifications: **Open** on the proposal, **Close** on "you can close". Their people are notified **even away from home**, since they can open or close from their phone. Windows are never opened in the rain or in strong wind.

A room becomes **unknown** (no opportunity, no advice) when no temperature or humidity value is available.

## 5. Settings (options)

Settings → Devices & services → Airing → **Configure**: outdoor and presence, night, notifications, **thresholds**, **forgotten windows** and **night cooling**.

### Thresholds

| Threshold | Default |
|---|---|
| Cool: indoor above | 25 °C |
| Cool: outdoor cooler by at least | 2 °C |
| Dry: relative humidity from | 60 % |
| Dry: humidity excess from | 2 g/m³ |
| Close: excess below | 1 g/m³ |
| Cold outside below | 18 °C |
| Close: open for at least | 5 min |
| Close: humidity drop under (in 10 min) | 0.2 g/m³ |
| Close: room cooled by (below the cooling threshold) | 2 °C, so 23 °C |
| Minimum comfort temperature | 18 °C |
| Delay before an opportunity / before ending it | 15 min / 5 min |
| Missed opportunity from | 15 min |
| Useful opening: drop of | 0.5 g/m³ |
| Short airing below (5–10 min instead of 15–30 min) | 10 °C |
| Delay after coming home | 10 min |
| Clear notifications at | 04:00 |

### Forgotten windows

The contact sensors of every room are watched, plus **Other windows** (kitchen, bathroom… windows outside the rooms). Motorized windows are left to the safety below.

| Setting | Default |
|---|---|
| Rain: opened in the rain after | 2 min (a window already open when the rain starts is reported at once) |
| Cold: open for / outdoor below | 30 min / 15 °C |
| Reminder every | 60 min |

The notification goes to the people at home (everyone when nobody is at home) and is removed when the windows are closed.

### Night cooling

| Setting | Default |
|---|---|
| Windows to open | Motorized windows (`cover`), for example the roof windows upstairs |
| Indoor temperature sensors | Their average is compared with outdoor |
| Opening position | 25 % |
| Open: indoor above / outdoor cooler by at least | 23 °C / 2 °C |
| Close: indoor below | 21 °C |
| Close: outdoor no longer cooler by | 0.5 °C |
| Open: gusts below | 30 km/h (with a gust sensor) |
| Safety: close above | 40 km/h |

Turn it on with the **Night cooling** switch (off by default).

## How it decides

- **Dry**: indoor relative humidity ≥ 60 % **and** excess (indoor − outdoor absolute humidity) ≥ 2 g/m³.
- **Cool**: indoor > 25 °C **and** outdoor ≤ indoor − 2 °C.
- Conditions must hold 15 min, with everything closed, outside the night and the rain, for the opportunity to start. It ends 5 min after they are gone, immediately at night, in the rain or when the room is opened (then it is "seized").
- The **proposal** groups all rooms with an opportunity and is sent to the people at home. Up to 3 rooms, one **Ok** button per room; from 4 rooms, a single **Ok** for all. **Ok** silences that room until its opportunity ends.
- Nobody at home: nothing is sent; the proposal goes out 10 min after someone comes home.
- **You can close** follows the reason the window was opened for, in every season, after 5 min open:
  - **opened to dry**: excess below 1 g/m³ (whatever the outdoor temperature), relative humidity back 5 points under the drying threshold (55 %), or absolute humidity that dropped less than 0.2 g/m³ in 10 min;
  - **opened to cool**: room below 23 °C (cooling threshold − 2 °C), outdoor no longer cooler (≥ indoor − 0.5 °C, the night cooling setting), or temperature that dropped less than 0.2 °C in 10 min;
  - opened for **both**: when both are done;
  - **opened without an opportunity**: excess below 1 g/m³, or, when it is below 18 °C outside, a room that lost more than 2 °C since the opening or fell under 18 °C;
  - **always** when it rains.

  The notification says why ("air dried: 7.1 g/m³ vs 6.8 outside", "room cooled to 22.8 °C", "warmer outside than inside"), and so does the `close_reason` attribute of the Advice sensor. Once given, the advice stays until the window is closed (rain aside).
- Every day at 04:00, the notifications of the day before are removed everywhere.
- **People per room**: each person receives the rooms they are allowed for, in a single notification. Up to 3 rooms one **Ok** per room, from 4 rooms a single **Ok**. With motorized windows, **Open** buttons are added; phones show at most 3 buttons, so the Open buttons are grouped first ("Open" for all), then the Ok buttons.
- **Night cooling** (switch on), outside the day: opens the windows that are closed when the average indoor temperature is above 23 °C, outdoor is cooler by at least 2 °C, it does not rain and gusts stay below 30 km/h. Closes **only what it opened** in the rain, above 40 km/h, when outdoor is no longer cooler (≥ indoor − 0.5 °C), below 21 °C indoors, at daytime or when the switch is turned off. Notifications on opening and closing.
- **Rain and wind safety**: in the rain or above 40 km/h, every open motorized window is closed, even one opened by hand. A window still open after a close command (obstacle, fault) is not commanded again for 10 minutes.
- Nothing moves during the first 2 minutes after Home Assistant starts.

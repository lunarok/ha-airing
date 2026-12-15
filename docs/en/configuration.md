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
| Humidity sensors | Optional. Relative humidity, one or more, same rule. **Empty: a room with temperature only** (see below). |
| Absolute humidity sensors | Optional, used instead of the computation (needs relative humidity too). |
| CO2 sensors | Optional, in ppm. The highest value counts. Adds the "renew the air" reason (see below). |
| Windows and doors | Contact sensors (`on` = open) or **motorized windows** (`cover`, open when open or position > 0). The room is open when any is open. |
| Rain sensors of the room | Optional, for example the rain sensor of a roof window. Added to the rain of the house, for this room only (no opportunity, its motorized windows are closed). |
| People | Who receives this room's notifications. Empty: the people of the settings. Example: the living room for the whole family, a bedroom for its occupant only. |
| Notify even away from home | Send this room's notifications to its people even when they are away: to open or close motorized windows from a phone, or for a utility room. Rooms with motorized windows of 0.2 keep it on. |
| Maximum opening time | Default 30 min, **10 min** when it is colder outside than the short airing threshold (10 °C). Beyond, "you can close (open for 30 min)", and an automatic opening is closed. `0`: no limit. |

A room becomes **unknown** (no opportunity, no advice) when no temperature value, or (with humidity sensors) no humidity value, is available.

### Room with temperature only

Without a humidity sensor, a room can **only be cooled**: no drying opportunity, no absolute humidity, excess, dew point or comfort values (these entities are not created, and are removed when you take the humidity away from a room). Its advice is `open_to_cool`, `close` or `nothing`, and an opening is **useful** when it seized an opportunity or lowered the temperature by 0.5 °C (threshold "Useful opening: temperature drop of"). Typical use: a landing or a bathroom under the roof, with roof windows and a temperature sensor.

### CO2 (optional)

A room with **CO2 sensors** (`sensor` with the `carbon_dioxide` device class, in ppm) gets a third reason to air, **renew the air** (`co2`). With several sensors, the **highest** value counts: the room is as stale as its worst spot. A room without CO2 sensor behaves exactly as before.

- **Opportunity** when CO2 reaches 1000 ppm (threshold "Renew the air: CO2 from"), **whatever the outdoor humidity or temperature**: stale air is worth renewing even when it is humid or warm outside. Rain, night (see automatic mode below), the delays, Ok and the people of the room apply as for the other reasons. In the cold, the proposal says "5 to 10 min" and the maximum opening time in the cold (10 min) applies.
- **Advice** `open_to_ventilate` ("Open to renew the air"); drying wins when both apply.
- **You can close** when CO2 falls below 800 ppm (`co2_low`), when it no longer drops (less than 30 ppm in 10 min, `co2_plateau`), when the room gets cold while it is cold outside (`room_cold`), or after the maximum opening time.
- An opening is also **useful** when it lowered CO2 by 200 ppm. The journal of these rooms adds `co2_before`, `co2_after` and `co2_drop`, and the summary shows "CO2 1450 → 720 ppm" for an airing for stale air.
- A **CO2** sensor (ppm, highest value) is created on the room device.
- **Automatic mode**: "Renew the air" can be ticked in "Open automatically to" (at the open position). It is not ticked for you on a room that was already automatic. At night, the room renews stale air only in automatic mode with "Also open at night" ticked, **without any notification** (neither the opening nor the closing); a room in Notify mode never proposes at night. The rain and wind safety still close the windows.

### Motorized windows of a room

When a room has motorized windows (`cover`), a second step sets how it uses them:

| Setting | Meaning | Default |
|---|---|---|
| Mode | **Notify**: an **Open** button on the proposal and **Close** on "you can close" (as in 0.2). **Automatic**: the room opens and closes them by itself. **Off**: the room never moves them (no buttons, no action, and the rain safety leaves them alone unless they are night cooling windows). Also a **Window mode** select on the room device. | Notify |
| Windows to drive | The windows opened and closed in automatic mode. | all |
| Open position | Slider. Example: 40 %, enough to renew the air without letting a light rain in. | 100 % |
| Position to dry / to cool | Optional, one position per reason (for example 100 % to dry, 30 % to cool). With both reasons, the larger one. | open position |
| Open automatically to | Dry, cool, renew the air (rooms with CO2). | dry and cool |
| Conditions that prevent opening | Entities that forbid opening: an alarm panel blocks unless `disarmed`, other entities block when `on`, or in the **blocking states** you give. Unavailable or missing: blocks. While one blocks, what the room opened is closed. | none |
| Also open at night (cool, renew the air) | Cooling, and stale air (CO2, when "Renew the air" is ticked) at night, silently for CO2. Otherwise the night closes what the room opened. | no |
| Notify automatic openings | A notification when it opens (with a **Close** button) and when it closes, with the reason. | yes |

**Automatic mode**, step by step:

- **Opening** when the room's opportunity starts (after the 15 min delay), for an allowed reason, without a blocking condition, without rain (house or room), with gusts below 30 km/h (with a gust sensor), outside the night (unless "also open at night", for cooling or CO2), and only the windows that are closed. Nothing moves in the 2 minutes after Home Assistant starts.
- **It closes only what it opened**, at the first of: "you can close" (air renewed, room cooled…), maximum opening time, night, blocking condition, rain or strong wind (the safety), room no longer tracked, mode changed to Notify or Off. Then it does not open again for 30 min.
- **Taken over by hand**: a window moved away from the commanded position (more than 5 %) or closed by hand is no longer managed until its next opening. A window that does not get there within 10 min is given up.
- What it opened survives a restart. No "you can close" for what it closes itself, and no proposal for the room: an information instead ("🤖 Bedroom: Roof window opened to 40 % to dry (…)" with **Close**, then "🪟 Bedroom: Roof window closed (air dried: …)"), one notification per room, replaced.
- The journal marks these openings `automatic: true`, and the summary adds "Including 2 automatic opening(s)".

Example, **a room under the roof in automatic**: Landing, temperature sensor only, 2 roof windows, rain sensor of a roof window as room rain; Automatic, open position 30 %, cool only, condition `alarm_control_panel.house` (blocks unless disarmed), also open at night to cool, maximum opening time 120 min (and 120 min in the cold). The landing then cools itself day and night, and closes when it is cool enough, warmer outside, armed, raining or windy.

### Night cooling or a room in automatic?

- The **night cooling** (Configure → Night cooling) drives a group of windows on one average temperature, at night only, with its own thresholds. Simple for a whole floor.
- A **room in automatic** decides with its own sensors, day and night (with "also open at night"), to dry or to cool, and says why it closes.
- Both can coexist: a window is owned by the one that opened it, and the other never closes it (the rain and wind safety aside). The night cooling leaves a window opened by a room at its position.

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
| Useful opening: temperature drop of (rooms without humidity) | 0.5 °C |
| Renew the air: CO2 from (rooms with CO2) | 1000 ppm |
| Close: CO2 below (lower than the threshold above) | 800 ppm |
| Useful opening: CO2 drop of | 200 ppm |
| Short airing below (5–10 min instead of 15–30 min) | 10 °C |
| Delay after coming home | 10 min |
| Clear notifications at | 04:00 |

### Forgotten windows

The contact sensors of every room are watched, plus **Other windows** (kitchen, bathroom… windows outside the rooms). For the rain and the cold, motorized windows are left to the safety below.

| Setting | Default |
|---|---|
| Rain: opened in the rain after | 2 min (a window already open when the rain starts is reported at once) |
| Cold: open for / outdoor below | 30 min / 15 °C |
| Cold: also colder outside than inside by | 0 °C (off: the outdoor threshold alone) |
| Heat: open for | 15 min |
| Heat: warmer outside than inside by | 1 °C |
| Heat: inside above | 24 °C |
| Indoor temperature of the other windows | Empty: the mean of the rooms |
| Reminder every | 60 min |

**Heat coming in** (summer): a window open for 15 min while it is at least 1 °C warmer outside than inside, with more than 24 °C inside, is reported: "🌡️ It is 31.0 °C outside and 25.0 °C inside (Bedroom): close Bedroom window to keep the cool." Inside is the temperature of the window's room; for the other windows, the reference sensors or the mean of the rooms. It is not reported when the room was opened to cool or to dry it (the "you can close" advice takes care of it), nor during the night cooling. The report goes away when the window is closed or once it is no longer warmer outside.

- Motorized windows of the rooms (Notify or Automatic mode) and the night cooling windows are watched for the heat too. Opened by hand, they get the notification with a **Close** button. Opened by a room in automatic mode, the room closes them itself (cause `heat_in`) and does not open them again while it is warmer outside, except to cool or to dry.
- Turned on and off with the **Report the heat coming in** switch: on for a new installation, **off after updating from 1.0** (no change until you turn it on).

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
- **Renew the air** (rooms with CO2 sensors): CO2 ≥ 1000 ppm, whatever the weather outside.
- Conditions must hold 15 min, with everything closed, outside the night and the rain, for the opportunity to start. It ends 5 min after they are gone, immediately at night, in the rain or when the room is opened (then it is "seized").
- The **proposal** groups all rooms with an opportunity and is sent to the people at home. Up to 3 rooms, one **Ok** button per room; from 4 rooms, a single **Ok** for all. **Ok** silences that room until its opportunity ends.
- Nobody at home: nothing is sent; the proposal goes out 10 min after someone comes home.
- **You can close** follows the reason the window was opened for, in every season, after 5 min open:
  - **opened to dry**: excess below 1 g/m³ (whatever the outdoor temperature), relative humidity back 5 points under the drying threshold (55 %), or absolute humidity that dropped less than 0.2 g/m³ in 10 min;
  - **opened to cool**: room below 23 °C (cooling threshold − 2 °C), outdoor no longer cooler (≥ indoor − 0.5 °C, the night cooling setting), or temperature that dropped less than 0.2 °C in 10 min;
  - **opened to renew the air**: CO2 below 800 ppm, CO2 that dropped less than 30 ppm in 10 min, or, when it is below 18 °C outside, a room that lost more than 2 °C since the opening or fell under 18 °C;
  - opened for **several reasons**: when all are done;
  - **opened without an opportunity**: excess below 1 g/m³, or, when it is below 18 °C outside, a room that lost more than 2 °C since the opening or fell under 18 °C;
  - **always** when it rains, and when the window has been open longer than the room's maximum opening time (30 min, 10 min in the cold), in every mode.

  The notification says why ("air dried: 7.1 g/m³ vs 6.8 outside", "room cooled to 22.8 °C", "warmer outside than inside"), and so does the `close_reason` attribute of the Advice sensor. Once given, the advice stays until the window is closed (rain aside).
- Every day at 04:00, the notifications of the day before are removed everywhere.
- **People per room**: each person receives the rooms they are allowed for, in a single notification. Up to 3 rooms one **Ok** per room, from 4 rooms a single **Ok**. With motorized windows, **Open** buttons are added; phones show at most 3 buttons, so the Open buttons are grouped first ("Open" for all), then the Ok buttons.
- **Night cooling** (switch on), outside the day: opens the windows that are closed when the average indoor temperature is above 23 °C, outdoor is cooler by at least 2 °C, it does not rain and gusts stay below 30 km/h. Closes **only what it opened** in the rain, above 40 km/h, when outdoor is no longer cooler (≥ indoor − 0.5 °C), below 21 °C indoors, at daytime or when the switch is turned off. Notifications on opening and closing.
- **Rain and wind safety**: in the rain or above 40 km/h, every open motorized window is closed, even one opened by hand (not those of a room whose mode is Off). A room's own rain sensors close that room's windows. A window still open after a close command (obstacle, fault) is not commanded again for 10 minutes.
- Nothing moves during the first 2 minutes after Home Assistant starts.

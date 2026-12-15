# Actions and events

[Français](../fr/actions.md)

## `airing.get_journal`

Returns the journal (response only).

| Field | Values |
|---|---|
| `period` | `today` (default: since midnight or the last reset), `yesterday`, `custom` |
| `start`, `end` | For `custom` (`end` defaults to now) |
| `rooms` | Room names (default: all) |

Response: `openings` (start, end, duration, temperature and absolute humidity before and after, outdoor absolute humidity, opportunity, reasons, drop, useful; for a room with CO2, `co2_before`, `co2_after`, `co2_drop` in ppm), `missed`, `active_opportunities`, and `summary` with `text` (translated, ready to send), `useful_count`, `other_count`, `other_minutes`, `missed_count` (including the opportunity in progress).

Evening summary example:

```yaml
- action: airing.get_journal
  data:
    period: today
  response_variable: airing
- action: notify.example_chat
  data:
    message: "{{ airing.summary.text }}"
- action: airing.reset_journal
```

An opening is **useful** when it seized an opportunity or lowered absolute humidity by at least 0.5 g/m³.

## `airing.reset_journal`

Starts a new journal day: the "today" counters go back to zero. Past entries are kept (the last 200) unless `all: true`.

## `airing.evaluate`

Evaluates every room now.

## `airing.open_windows`, `airing.close_windows`

Open or close the motorized windows of rooms (`rooms`: room names, default all rooms with motorized windows, except those whose mode is Off). Opening uses each room's open position, or `position` (1–100 %), and is refused in the rain or strong wind. Closing a room that opened by itself ends its automatic opening.

```yaml
- action: airing.open_windows
  data:
    rooms: [Bedroom]
    position: 40
```

## Events

| Event | Data |
|---|---|
| `airing_opportunity_started` | `room_id`, `room`, `reasons`, `reason_text` |
| `airing_opportunity_ended` | `room_id`, `room`, `reasons`, `seized`, `missed`, `duration_min` |
| `airing_opening_closed` | the journal entry: `room`, `start`, `end`, `duration_min`, values before and after, `drop`, `temperature_drop`, `useful`, `automatic`… |
| `airing_windows_opened` | `room_id`, `room`, `windows`, `position`, `automatic` (`false` for the Open button or the action; `true` with `reasons` when the room opened by itself) |
| `airing_windows_closed` | `room_id`, `room`, `windows`, `reason` (`close_advice`, `max_duration`, `night`, `blocked`, `rain`, `wind`, `manual`, `disabled`, `heat_in`), `automatic`: the end of an automatic opening |
| `airing_window_forgotten` | `windows`, `new` (empty for a reminder), `reasons`, `rain`, `cold`, `heat`, `outdoor` (°C), `indoor` (°C per window) |
| `airing_night_cooling_opened` | `windows`, `position`, `floor_temperature`, `outdoor_temperature` |
| `airing_night_cooling_closed` | `windows`, `reason` (`rain`, `wind`, `warm_outside`, `cool_enough`, `day`, `disabled`) |
| `airing_safety_closed` | `windows`, `reason` (`rain`, `wind`) |

## Notification buttons

The buttons send `mobile_app_notification_action` with:

| Action | Effect |
|---|---|
| `AIRING_OK_<room id>`, `AIRING_OK_ALL` | Silence the room (or all rooms) until the opportunity ends |
| `AIRING_OPEN_<room id>`, `AIRING_OPEN_ALL` | Open the motorized windows (and silence the room) |
| `AIRING_CLOSE_<room id>`, `AIRING_CLOSE_ALL` | Close the motorized windows (also on the notification of an automatic opening) |
| `AIRING_HEAT_CLOSE` | Close the motorized windows letting the heat in (forgotten windows notification) |

One Ok per room up to 3 rooms, a single Ok from 4 rooms. Open buttons are added for rooms with motorized windows; at most 3 buttons are shown, the Open buttons being grouped first. If you notify through your own script, add `{{ actions }}` to the companion app's `data.actions` to get them. Each person receives a notification with their own rooms: your script is called once per group of people, with `recipients`.

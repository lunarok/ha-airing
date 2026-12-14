# Actions and events

[Français](../fr/actions.md)

## `airing.get_journal`

Returns the journal (response only).

| Field | Values |
|---|---|
| `period` | `today` (default: since midnight or the last reset), `yesterday`, `custom` |
| `start`, `end` | For `custom` (`end` defaults to now) |
| `rooms` | Room names (default: all) |

Response: `openings` (start, end, duration, temperature and absolute humidity before and after, outdoor absolute humidity, opportunity, reasons, drop, useful), `missed`, `active_opportunities`, and `summary` with `text` (translated, ready to send), `useful_count`, `other_count`, `other_minutes`, `missed_count` (including the opportunity in progress).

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

## Events

| Event | Data |
|---|---|
| `airing_opportunity_started` | `room_id`, `room`, `reasons`, `reason_text` |
| `airing_opportunity_ended` | `room_id`, `room`, `reasons`, `seized`, `missed`, `duration_min` |
| `airing_opening_closed` | the journal entry: `room`, `start`, `end`, `duration_min`, values before and after, `drop`, `useful`… |

## Notification buttons

The **Ok** buttons send `mobile_app_notification_action` with `action: AIRING_OK_<room id>` (one per room, up to 3 rooms) or `AIRING_OK_ALL` (4 rooms or more). If you notify through your own script, add `{{ actions }}` to the companion app's `data.actions` to get them.

# Entities

[Français](../fr/entities.md)

## Per room (one device per room, in its area)

| Entity | Type | Notes |
|---|---|---|
| Airing opportunity | `binary_sensor` | Attributes: `reasons` (`dry`, `cool`), `reason_text` ("dry (8.9 g/m³ vs 5.1 outside)"), `since`, `acknowledged` (Ok pressed). |
| Advice | `sensor` (enum) | `open_to_dry`, `open_to_cool`, `close`, `nothing`; `unknown` when the sensors are unavailable. |
| Open | `binary_sensor` (window) | One of the room's openings is open. Attribute `since`. |
| Absolute humidity | `sensor`, g/m³ | Computed (Magnus formula) or from your sensors. |
| Humidity excess | `sensor`, g/m³ | Indoor − outdoor absolute humidity. |
| Dew point | `sensor`, °C | Condensation risk on a colder wall. |
| Openings today, Useful openings today, Time open today, Missed opportunities today | `sensor` | Since midnight or the last `airing.reset_journal`. |
| Last humidity drop | `sensor`, g/m³ | Effect of the last airing (before − after). |
| Tracked | `switch` | Off: no opportunity, proposal or journal for the room. |

## House

| Entity | Type |
|---|---|
| Rain | `binary_sensor` |
| Someone at home | `binary_sensor` (attribute `persons`) |
| Outdoor absolute humidity | `sensor`, g/m³ |
| Suspend notifications | `switch` (holidays) |

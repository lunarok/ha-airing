# Entities

[Français](../fr/entities.md)

## Per room (one device per room, in its area)

| Entity | Type | Notes |
|---|---|---|
| Airing opportunity | `binary_sensor` | Attributes: `reasons` (`dry`, `cool`, `co2`), `reason_text` ("dry (8.9 g/m³ vs 5.1 outside)"), `since`, `acknowledged` (Ok pressed). |
| Advice | `sensor` (enum) | `open_to_dry`, `open_to_ventilate` (CO2), `open_to_cool`, `close`, `nothing`; `unknown` when the sensors are unavailable. Attribute `close_reason` with `close`: `rain`, `dried`, `humidity_back`, `dry_plateau`, `cooled`, `outdoor_warmer`, `cool_plateau`, `room_cold`, `too_long`, `co2_low`, `co2_plateau`. |
| Open | `binary_sensor` (window) | One of the room's openings is open. Attribute `since`. |
| Window mode | `select` | Rooms with motorized windows: `notify`, `automatic`, `off`. Changes the room's setting at once. |
| Automatic opening | `binary_sensor` (window) | Rooms with motorized windows: on while the room keeps windows it opened by itself. Attributes `windows`, `position`, `since`, `reasons`, `closes_at`, `last_close_reason`. |
| Time before closing | `sensor`, min | Rooms with motorized windows: minutes before the maximum opening time closes the automatic opening. |
| Absolute humidity | `sensor`, g/m³ | Computed (Magnus formula) or from your sensors. |
| Humidity excess | `sensor`, g/m³ | Indoor − outdoor absolute humidity. |
| Dew point | `sensor`, °C | Condensation risk on a colder wall. |
| CO2 | `sensor`, ppm | Rooms with CO2 sensors: the highest value of the room's sensors. |
| Openings today, Useful openings today, Time open today, Missed opportunities today | `sensor` | Since midnight or the last `airing.reset_journal`. Kept in the long-term statistics (`total_increasing`): useful openings per week… |
| Last humidity drop | `sensor`, g/m³ | Effect of the last airing (before − after). |
| Tracked | `switch` | Off: no opportunity, proposal or journal for the room. |

A room **without humidity** has no Absolute humidity, Humidity excess, Dew point, Last humidity drop nor comfort values.

### Comfort values

The values of the Thermal Comfort integration, for each room and for outdoors (outdoor ones on the house device). The most useful are **enabled**; the others exist **disabled**, enable them from the entity settings.

| Entity | Unit or states | Enabled |
|---|---|---|
| Dew point perception | `dry` … `severely_high` | yes |
| Frost point | °C | yes |
| Frost risk | `no_risk`, `unlikely`, `probable`, `high` | yes |
| Heat index | °C | yes |
| Humidex, Humidex perception | index, `comfortable` … `heat_stroke` | yes |
| Relative strain perception | states, attribute `relative_strain_index` (26–35 °C) | no |
| Summer / Winter Scharlau perception | states, attribute with the index | no |
| Summer simmer index, Summer simmer perception | °C, states | no |
| Wet-bulb temperature | °C | no |
| Thom's discomfort index, Thom's discomfort perception | °C, states | no |
| Humidity ratio | g/kg | no |
| Moist air enthalpy | kJ/kg | no |
| Vapor pressure deficit | kPa | no |

## House

| Entity | Type |
|---|---|
| Rain | `binary_sensor` |
| Someone at home | `binary_sensor` (attribute `persons`) |
| Outdoor absolute humidity | `sensor`, g/m³ |
| Outdoor dew point and comfort values | `sensor` (see above) |
| Forgotten windows | `binary_sensor` (problem); attributes `windows`, `reasons` (`rain`, `cold`, `heat`), `window_reasons` (reason per window) |
| Night cooling | `switch` (off by default) |
| Report the heat coming in | `switch` (on for a new installation, off after updating from 1.0) |
| Night cooling running | `binary_sensor`; attribute `windows` (the ones it opened) |
| Night cooling indoor temperature | `sensor`, °C (average of its sensors) |
| Suspend notifications | `switch` (holidays) |

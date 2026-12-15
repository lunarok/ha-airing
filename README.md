# Airing for Home Assistant

[Version française](README.fr.md)

<img src="docs/brand/icon.svg" alt="Airing icon" width="96" align="right">

**Airing** tells you, room by room, **when to air, why, and when to close again**. It keeps a **journal** of airings (useful ones, useless ones, missed opportunities) and sends a short summary you can read every evening.

- Computes absolute humidity, humidity excess, dew point and **every comfort value** of the Thermal Comfort integration (heat index, humidex, frost point and frost risk, perceptions…), indoors and outdoors: no extra integration needed.
- An **opportunity** opens when a room needs **drying** (humid inside, drier outside) or **cooling** (hot inside, cooler outside), or, with an optional **CO2 sensor**, when the air is **stale** (CO2 above 1000 ppm, whatever the weather outside), never at night or in the rain.
- Notifies **only the people at home**, with an **Ok** button that silences the reminder for the whole airing window. Each room can have **its own people** (the living room for the whole family, a bedroom for its occupant).
- **Motorized windows**: **Open** and **Close** buttons on the notifications, or a room in **automatic mode** that opens them by itself (to dry, to cool or to renew the air, at the position you choose) and closes what it opened when the air is renewed, after a maximum time, at night, when the alarm is armed, in the rain or the wind.
- **Rooms without a hygrometer**: a room with a temperature sensor only can still be cooled (a landing or a bathroom under the roof).
- **Night cooling**: opens the roof windows in the evening and at night when it is warm inside and cooler outside, and closes what it opened. **Rain and wind safety** closes every open motorized window.
- **Forgotten windows**: alert when a window stays open in the rain, the cold, or lets the heat in on a summer day.
- Says when you **can close** again.
- Several sensors per room: averaged, and the others take over when one fails.
- Persistent journal, `airing.get_journal` action with a ready-to-read summary.
- A **Lovelace card**, loaded automatically: one tile per room (advice, values, window mode, automatic opening and its closing time, Ok / Open / Close buttons), house banner and today's journal.
- Configured entirely from the UI, in English and French.

## Installation

HACS → Integrations → ⋮ → Custom repositories → `https://github.com/lunarok/ha-airing` (Integration), then install **Airing** and restart Home Assistant. Details in [docs/en/installation.md](docs/en/installation.md).

## Configuration

Settings → Devices & services → Add integration → **Airing**. Then add one **Room** per room from the integration page. See [docs/en/configuration.md](docs/en/configuration.md).

## Documentation

- [Installation](docs/en/installation.md)
- [Configuration](docs/en/configuration.md)
- [Entities](docs/en/entities.md)
- [Actions and events](docs/en/actions.md)
- [Lovelace card](docs/en/card.md)
- [Troubleshooting](docs/en/troubleshooting.md)
- [FAQ](docs/en/faq.md)

## Roadmap

| Version | Content |
|---|---|
| 0.1 ✓ | Rooms, calculations, opportunities (dry and cool), advice, proposal and "you can close" notifications, Ok buttons, people at home only, several sensors per room, persistent journal, `get_journal`, diagnostics, repairs |
| 0.2 ✓ | Motorized windows ("Open" button), authorized people per room, all comfort values (heat index, comfort level…), forgotten windows, night cooling |
| 0.2.1 ✓ | "You can close" in every season, following the reason of the opening; Home Assistant 2026.8+ device registry |
| 0.3 ✓ | Rooms without a humidity sensor, automatic opening and closing of motorized windows per room, maximum opening time reminder, "notify even away" per room |
| 0.4 ✓ | Lovelace card: tiles per room with window mode, automatic opening and buttons, house banner, today's journal |
| 1.0 ✓ | Optional CO2 sensors per room: "renew the air" opportunity, "you can close" when CO2 is back down, automatic mode, journal, card |
| 1.1 ✓ | Forgotten windows letting the heat in (summer), with a switch; optional cold margin relative to the room |
| Later | Weather forecast for the best moment |

## License

See [LICENSE](LICENSE).

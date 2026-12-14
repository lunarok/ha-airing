# Airing for Home Assistant

[Version française](README.fr.md)

<img src="docs/brand/icon.svg" alt="Airing icon" width="96" align="right">

**Airing** tells you, room by room, **when to air, why, and when to close again**. It keeps a **journal** of airings (useful ones, useless ones, missed opportunities) and sends a short summary you can read every evening.

- Computes absolute humidity, humidity excess and dew point itself (no extra integration needed).
- An **opportunity** opens when a room needs **drying** (humid inside, drier outside) or **cooling** (hot inside, cooler outside), never at night or in the rain.
- Notifies **only the people at home**, with an **Ok** button that silences the reminder for the whole airing window.
- Says when you **can close** again.
- Several sensors per room: averaged, and the others take over when one fails.
- Persistent journal, `airing.get_journal` action with a ready-to-read summary.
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
- [Troubleshooting](docs/en/troubleshooting.md)
- [FAQ](docs/en/faq.md)

## Roadmap

| Version | Content |
|---|---|
| 0.1 | Rooms, calculations, opportunities (dry and cool), advice, proposal and "you can close" notifications, Ok buttons, people at home only, several sensors per room, persistent journal, `get_journal`, diagnostics, repairs |
| 0.2 | Motorized windows ("Open" button), authorized people per room, all comfort values (heat index, comfort level…), forgotten windows, night cooling |
| 0.3 | Lovelace card |
| 0.4 | Summer cooling |

## License

See [LICENSE](LICENSE).

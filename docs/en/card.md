# Lovelace card

[Français](../fr/card.md)

Airing comes with its own card. It is **loaded automatically** by the integration: there is no Lovelace resource to add, and the browser gets the new version after each update (the file is served from a versioned path).

## Add the card

Edit a dashboard → **Add card** → search for **Airing** (or "Aération"). The visual editor offers every option. In YAML:

```yaml
type: custom:airing-card
```

That is enough: Airing has a single entry, and the card finds its rooms by itself.

## What it shows

**One tile per room**

- Name, window icon (open or closed) and how long it has been open.
- The advice in color: "Open to dry", "Open to cool", "You can close", "Nothing to do", with the reason and its values (for example "dry (8.9 g/m³ vs 5.1 outside)", or "air dried: 7.1 g/m³ vs 6.8 outside" when you can close).
- Temperature, relative humidity, absolute humidity inside and outside, humidity excess. A room **without a humidity sensor** only shows its temperature. A room with CO2 sensors also shows its CO2 (ppm), and its advice can be "Open to renew the air".
- For a room with motorized windows: the **window mode** selector (Notify, Automatic, Off), the same setting as the room's "Window mode" entity.
- During an **automatic opening**: the position, the reason and the **planned closing time** (maximum duration), for example "Opened automatically at 40 % to dry, closes at 15:30".
- Buttons, as on the notifications: **Ok** (silences the proposal for this room), **Open** (opens its motorized windows, refused in the rain or strong wind), **Close** (closes its motorized windows; for an automatic opening, the room lets them go).
- A room whose following is switched off is dimmed.

**House banner**: outdoor temperature, rain, gusts, night, someone at home, **forgotten windows** (red, one chip per reason with its icon: rain, cold, heat), night cooling in progress, and two switches: night cooling and notifications.

**Today's journal**: one timeline per room from midnight to midnight, with the openings (bars), **automatic openings** (striped bars), the current opportunity (hatched) and missed opportunities (orange), a red line for now, a one-line summary ("3 opening(s), 2 useful · 1 automatic · 1 missed opportunity(ies)") and the last openings with their effect (absolute humidity before → after, or temperature for a room without humidity).

## Options

| Option | Default | Meaning |
|---|---|---|
| `entry` | the Airing entry | Config entry id (only useful if you have several) |
| `title` | "Airing" | Card title; empty to hide it |
| `rooms` | all | Rooms to show, in this order (names or ids) |
| `show_house` | `true` | House banner |
| `show_journal` | `true` | Today's journal |
| `compact` | `false` | Tiles without values, journal without the list of openings |

```yaml
type: custom:airing-card
title: Upstairs
rooms:
  - Bedroom
  - Landing
show_journal: false
```

## Language

Texts follow the language of your Home Assistant profile (English or French).

## Troubleshooting

- **"Custom element doesn't exist: airing-card"**: reload the page (Ctrl+F5) after installing or updating; the integration must be loaded.
- **"Airing is not loaded"**: the integration entry is disabled or failed to start; see Settings → Devices & services.

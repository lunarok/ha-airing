# Troubleshooting

[Français](../fr/troubleshooting.md)

- **Advice is "unknown"**: no temperature or humidity value is available for the room. Check the sensors in Developer tools → States.
- **No notification**: check that someone is at home (*Someone at home* entity), that it is not night, that *Suspend notifications* is off, and that the room is *Tracked*. Notifications are held 10 min after someone comes home.
- **Repair "nobody can be notified"**: no configured person has a phone with the companion app. Link the phone's device tracker to the person (Settings → People), or choose another way to send.
- **Repair "entities not found"**: a sensor was renamed or removed. Change the room (⋮ → Reconfigure) or the settings.
- **Diagnostics**: Settings → Devices & services → Airing → ⋮ → Download diagnostics (people, link and action are masked). Attach it to an [issue](https://github.com/lunarok/ha-airing/issues).
- **Debug logs**:

```yaml
logger:
  logs:
    custom_components.airing: debug
```

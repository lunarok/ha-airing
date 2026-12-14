# FAQ

[Français](../fr/faq.md)

**Do I still need Thermal Comfort?** No: Airing computes absolute humidity, excess, dew point and the other comfort values (heat index, humidex, frost risk, perceptions…). The rarely used ones are disabled by default; enable them from the entity settings.

**Why does Ok last until the opportunity ends?** Ok means "I've seen it": the room stays quiet for this airing window. A new opportunity later in the day is proposed again.

**Why one Ok per room up to 3 rooms only?** Phones show at most three buttons on a notification; from 4 rooms a single Ok covers them all.

**Who receives the notifications?** The people of each room (or the people of the settings), when they are at home, or even away when the room's "Notify even away from home" is on (rooms with motorized windows of 0.2 keep it on). The 04:00 clean-up removes notifications on every configured person's phone.

**Can a room have several sensors?** Yes: they are averaged, and when one fails the others are used.

**What about motorized roof windows?** Add them as openings of their room: notifications get Open and Close buttons. For night cooling, list them in Configure → Night cooling and turn on the Night cooling switch. Whatever happens, they are closed in the rain and in strong wind.

**Can the integration open my roof windows by itself?** Yes: set the room's window mode to Automatic (in the room's settings, or with its Window mode select). It opens when the room has an opportunity, at the position you chose, and closes what it opened when the air is renewed, after the maximum opening time, at night, when a condition blocks (alarm armed…), in the rain or strong wind. Move or close the window by hand and the room lets it go.

**My landing has roof windows but no hygrometer.** Leave the humidity sensors empty: the room only cools, from its temperature, and can be in automatic mode.

**Why "you can close (open for 30 min)"?** It is the room's maximum opening time (10 min in the cold), a reminder for a window left open. Set it to 0 in the room's settings for no limit.

**Does the night cooling close a window I opened by hand?** Not for its own reasons (warm outside, cool enough, daytime): it only closes what it opened. The rain and wind safety closes every open motorized window, even one opened by hand. A window opened by a room in automatic mode stays that room's: the night cooling neither closes nor lowers it.

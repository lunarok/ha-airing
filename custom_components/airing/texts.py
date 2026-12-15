"""Texts built by the integration at runtime (notifications, summaries).

Entity names, states and config flow labels live in the translation files.
Notification and summary texts are assembled here because Home Assistant has
no translation category for free text sent to a phone.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .const import REASON_CO2, REASON_COOL, REASON_DRY

_TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "title": "Airing",
        "dry": "dry ({inside} g/m³ vs {outside} outside)",
        "cool": "cool ({inside} °C vs {outside} °C outside)",
        "co2": "renew the air (CO2 {co2} ppm)",
        "and": " and ",
        "proposal": "🌬️ Air out: {rooms}. {duration}",
        "room_sep": "; ",
        "duration_short": "5 to 10 min with the window wide open.",
        "duration_long": "15 to 30 min with the window wide open.",
        "close": "🪟 You can close: {rooms}.",
        "close_room": "{room} ({why})",
        "close_rain": "rain",
        "close_dried": "air dried: {inside} g/m³ vs {outside} outside",
        "close_humidity_back": "humidity back to {humidity} %",
        "close_dry_plateau": "humidity no longer dropping: {inside} g/m³ vs {outside} outside",
        "close_cooled": "room cooled to {temperature} °C",
        "close_outdoor_warmer": "warmer outside than inside: {outdoor} °C vs {temperature} °C",
        "close_cool_plateau": "temperature no longer dropping: {temperature} °C",
        "close_room_cold": "room getting cold: {temperature} °C",
        "close_too_long": "open for {minutes} min",
        "close_co2_low": "air renewed: CO2 {co2} ppm",
        "close_co2_plateau": "CO2 no longer dropping: {co2} ppm",
        "ok": "Ok",
        "ok_room": "Ok {room}",
        "useful_header": "Useful airings:",
        "useful_item": "{room} at {time} ({minutes} min, {before} → {after} g/m³)",
        "useful_item_temperature": "{room} at {time} ({minutes} min, {before} → {after} °C)",
        "useful_item_co2": "{room} at {time} ({minutes} min, CO2 {before} → {after} ppm)",
        "useful_item_no_values": "{room} at {time} ({minutes} min)",
        "automatic_part": "Including {count} automatic opening(s).",
        "no_useful": "No useful airing.",
        "others": "{count} other opening(s) without real effect ({minutes} min).",
        "missed": "{count} missed opportunity(ies).",
        "nothing": "No airing today.",
        "open": "Open",
        "open_room": "Open {room}",
        "close_button": "Close",
        "close_button_room": "Close {room}",
        "reason_rain": "rain",
        "reason_wind": "strong wind",
        "reason_warm_outside": "no longer cooler outside",
        "reason_cool_enough": "cool enough",
        "reason_day": "daytime",
        "reason_disabled": "turned off",
        "safety_closed": "🌧️ Motorized windows closed ({reason}): {windows}.",
        "cooling_opened": "🌙 Night cooling: {count} window(s) opened to {position} % (inside {floor} °C, outside {outside} °C).",
        "cooling_closed": "☀️ Night cooling over ({reason}): {count} window(s) closed. Remember to close the manual windows.",
        "forgotten_rain": "🌧️ Open in the rain: {windows}.",
        "forgotten_cold": "🥶 Open in the cold ({outside} °C outside): {windows}.",
        "forgotten_heat": "🌡️ It is {outside} °C outside and {inside} °C inside ({place}): close {windows} to keep the cool.",
        "house": "house",
        "auto_opened": "🤖 {room}: {windows} opened to {position} % to {reason}.",
        "auto_closed": "🪟 {room}: {windows} closed ({why}).",
        "auto_close_max_duration": "open for {minutes} min",
        "auto_close_night": "night",
        "auto_close_blocked": "blocked by {entities}",
        "auto_close_rain": "rain",
        "auto_close_wind": "strong wind",
        "auto_close_disabled": "automatic mode turned off",
        "auto_close_heat_in": "warmer outside: {outside} °C vs {inside} °C",
    },
    "fr": {
        "title": "Aération",
        "dry": "assécher ({inside} g/m³ contre {outside} dehors)",
        "cool": "rafraîchir ({inside} °C contre {outside} °C dehors)",
        "co2": "renouveler l'air (CO2 {co2} ppm)",
        "and": " et ",
        "proposal": "🌬️ Aérer : {rooms}. {duration}",
        "room_sep": " ; ",
        "duration_short": "5 à 10 min fenêtre grande ouverte.",
        "duration_long": "15 à 30 min fenêtre grande ouverte.",
        "close": "🪟 Tu peux refermer : {rooms}.",
        "close_room": "{room} ({why})",
        "close_rain": "pluie",
        "close_dried": "air asséché : {inside} g/m³ contre {outside} dehors",
        "close_humidity_back": "humidité revenue à {humidity} %",
        "close_dry_plateau": "l'humidité ne baisse plus : {inside} g/m³ contre {outside} dehors",
        "close_cooled": "pièce rafraîchie à {temperature} °C",
        "close_outdoor_warmer": "dehors plus chaud que dedans : {outdoor} °C contre {temperature} °C",
        "close_cool_plateau": "la température ne baisse plus : {temperature} °C",
        "close_room_cold": "la pièce se refroidit : {temperature} °C",
        "close_too_long": "ouverte depuis {minutes} min",
        "close_co2_low": "air renouvelé : CO2 {co2} ppm",
        "close_co2_plateau": "le CO2 ne baisse plus : {co2} ppm",
        "ok": "Ok",
        "ok_room": "Ok {room}",
        "useful_header": "Aérations utiles :",
        "useful_item": "{room} à {time} ({minutes} min, {before} → {after} g/m³)",
        "useful_item_temperature": "{room} à {time} ({minutes} min, {before} → {after} °C)",
        "useful_item_co2": "{room} à {time} ({minutes} min, CO2 {before} → {after} ppm)",
        "useful_item_no_values": "{room} à {time} ({minutes} min)",
        "automatic_part": "Dont {count} ouverture(s) automatique(s).",
        "no_useful": "Aucune aération utile.",
        "others": "{count} autre(s) ouverture(s) sans réel effet ({minutes} min).",
        "missed": "{count} occasion(s) manquée(s).",
        "nothing": "Aucune aération aujourd'hui.",
        "open": "Ouvrir",
        "open_room": "Ouvrir {room}",
        "close_button": "Fermer",
        "close_button_room": "Fermer {room}",
        "reason_rain": "pluie",
        "reason_wind": "vent fort",
        "reason_warm_outside": "plus assez frais dehors",
        "reason_cool_enough": "assez frais",
        "reason_day": "journée",
        "reason_disabled": "désactivé",
        "safety_closed": "🌧️ Fenêtres motorisées refermées ({reason}) : {windows}.",
        "cooling_opened": "🌙 Rafraîchissement de nuit : {count} fenêtre(s) ouverte(s) à {position} % (dedans {floor} °C, dehors {outside} °C).",
        "cooling_closed": "☀️ Fin du rafraîchissement de nuit ({reason}) : {count} fenêtre(s) refermée(s). Pense à refermer les fenêtres manuelles.",
        "forgotten_rain": "🌧️ Ouvert sous la pluie : {windows}.",
        "forgotten_cold": "🥶 Ouvert dans le froid ({outside} °C dehors) : {windows}.",
        "forgotten_heat": "🌡️ Il fait {outside} °C dehors et {inside} °C dedans ({place}) : ferme {windows} pour garder la fraîcheur.",
        "house": "maison",
        "auto_opened": "🤖 {room} : {windows} ouverte(s) à {position} % pour {reason}.",
        "auto_closed": "🪟 {room} : {windows} refermée(s) ({why}).",
        "auto_close_max_duration": "ouverte depuis {minutes} min",
        "auto_close_night": "nuit",
        "auto_close_blocked": "bloqué par {entities}",
        "auto_close_rain": "pluie",
        "auto_close_wind": "vent fort",
        "auto_close_disabled": "mode automatique désactivé",
        "auto_close_heat_in": "plus chaud dehors : {outside} °C contre {inside} °C",
    },
}


def language(lang: str | None) -> str:
    """Return the supported language closest to the HA language."""
    if lang and lang.lower().startswith("fr"):
        return "fr"
    return "en"


def text(lang: str, key: str, **kwargs: object) -> str:
    """Return a formatted text."""
    return _TEXTS[language(lang)][key].format(**kwargs)


def number(lang: str, value: float | None, digits: int = 1) -> str:
    """Format a number with the decimal separator of the language."""
    if value is None:
        return "?"
    formatted = f"{value:.{digits}f}"
    if language(lang) == "fr":
        formatted = formatted.replace(".", ",")
    return formatted


def close_reason_text(
    lang: str,
    reason: str | None,
    *,
    temperature: float | None,
    humidity: float | None,
    absolute_humidity: float | None,
    outdoor_temperature: float | None,
    outdoor_absolute_humidity: float | None,
    open_minutes: int | None = None,
    co2: float | None = None,
) -> str:
    """Return why the room can be closed, with the values."""
    return text(
        lang,
        f"close_{reason or 'dried'}",
        inside=number(lang, absolute_humidity),
        outside=number(lang, outdoor_absolute_humidity),
        humidity=number(lang, humidity, 0),
        temperature=number(lang, temperature),
        outdoor=number(lang, outdoor_temperature),
        minutes=open_minutes if open_minutes is not None else "?",
        co2=number(lang, co2, 0),
    )


def reason_text(
    lang: str,
    reasons: list[str],
    *,
    temperature: float | None,
    absolute_humidity: float | None,
    outdoor_temperature: float | None,
    outdoor_absolute_humidity: float | None,
    co2: float | None = None,
) -> str:
    """Return the reason in words, with the values."""
    parts: list[str] = []
    if REASON_DRY in reasons:
        parts.append(
            text(
                lang,
                "dry",
                inside=number(lang, absolute_humidity),
                outside=number(lang, outdoor_absolute_humidity),
            )
        )
    if REASON_COOL in reasons:
        parts.append(
            text(
                lang,
                "cool",
                inside=number(lang, temperature),
                outside=number(lang, outdoor_temperature),
            )
        )
    if REASON_CO2 in reasons:
        parts.append(text(lang, "co2", co2=number(lang, co2, 0)))
    return text(lang, "and").join(parts)


def minutes(duration: timedelta) -> int:
    """Return a duration in whole minutes."""
    return round(duration.total_seconds() / 60)


def clock(value: datetime) -> str:
    """Return HH:MM."""
    return value.strftime("%H:%M")

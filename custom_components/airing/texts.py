"""Texts built by the integration at runtime (notifications, summaries).

Entity names, states and config flow labels live in the translation files.
Notification and summary texts are assembled here because Home Assistant has
no translation category for free text sent to a phone.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from .const import REASON_COOL, REASON_DRY

_TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "title": "Airing",
        "dry": "dry ({inside} g/m³ vs {outside} outside)",
        "cool": "cool ({inside} °C vs {outside} °C outside)",
        "and": " and ",
        "proposal": "🌬️ Air out: {rooms}. {duration}",
        "room_sep": "; ",
        "duration_short": "5 to 10 min with the window wide open.",
        "duration_long": "15 to 30 min with the window wide open.",
        "close": "🪟 You can close: {rooms}.",
        "close_room": "{room} ({inside} g/m³, {outside} outside)",
        "ok": "Ok",
        "ok_room": "Ok {room}",
        "useful_header": "Useful airings:",
        "useful_item": "{room} at {time} ({minutes} min, {before} → {after} g/m³)",
        "useful_item_no_values": "{room} at {time} ({minutes} min)",
        "no_useful": "No useful airing.",
        "others": "{count} other opening(s) without real effect ({minutes} min).",
        "missed": "{count} missed opportunity(ies).",
        "nothing": "No airing today.",
    },
    "fr": {
        "title": "Aération",
        "dry": "assécher ({inside} g/m³ contre {outside} dehors)",
        "cool": "rafraîchir ({inside} °C contre {outside} °C dehors)",
        "and": " et ",
        "proposal": "🌬️ Aérer : {rooms}. {duration}",
        "room_sep": " ; ",
        "duration_short": "5 à 10 min fenêtre grande ouverte.",
        "duration_long": "15 à 30 min fenêtre grande ouverte.",
        "close": "🪟 Tu peux refermer : {rooms}.",
        "close_room": "{room} ({inside} g/m³, {outside} dehors)",
        "ok": "Ok",
        "ok_room": "Ok {room}",
        "useful_header": "Aérations utiles :",
        "useful_item": "{room} à {time} ({minutes} min, {before} → {after} g/m³)",
        "useful_item_no_values": "{room} à {time} ({minutes} min)",
        "no_useful": "Aucune aération utile.",
        "others": "{count} autre(s) ouverture(s) sans réel effet ({minutes} min).",
        "missed": "{count} occasion(s) manquée(s).",
        "nothing": "Aucune aération aujourd'hui.",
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


def reason_text(
    lang: str,
    reasons: list[str],
    *,
    temperature: float | None,
    absolute_humidity: float | None,
    outdoor_temperature: float | None,
    outdoor_absolute_humidity: float | None,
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
    return text(lang, "and").join(parts)


def minutes(duration: timedelta) -> int:
    """Return a duration in whole minutes."""
    return round(duration.total_seconds() / 60)


def clock(value: datetime) -> str:
    """Return HH:MM."""
    return value.strftime("%H:%M")

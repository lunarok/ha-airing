"""Constants for the Airing integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "airing"

SUBENTRY_ROOM: Final = "room"

# Main entry options (stored in ConfigEntry.options)
CONF_OUTDOOR_TEMPERATURE: Final = "outdoor_temperature"
CONF_OUTDOOR_HUMIDITY: Final = "outdoor_humidity"
CONF_OUTDOOR_ABSOLUTE_HUMIDITY: Final = "outdoor_absolute_humidity"
CONF_RAIN: Final = "rain"
CONF_PERSONS: Final = "persons"
CONF_PRESENCE_ZONE: Final = "presence_zone"

CONF_NIGHT_MODE: Final = "night_mode"
NIGHT_MODE_TIME: Final = "time"
NIGHT_MODE_ENTITY: Final = "entity"
CONF_NIGHT_START: Final = "night_start"
CONF_NIGHT_END: Final = "night_end"
CONF_NIGHT_ENTITY: Final = "night_entity"
CONF_NIGHT_VALUES: Final = "night_values"

CONF_NOTIFY_MODE: Final = "notify_mode"
NOTIFY_MODE_MOBILE_APP: Final = "mobile_app"
NOTIFY_MODE_ACTION: Final = "action"
NOTIFY_MODE_PERSISTENT: Final = "persistent"
CONF_NOTIFY_ACTION: Final = "notify_action"
CONF_NOTIFY_DATA: Final = "notify_data"
CONF_DASHBOARD_LINK: Final = "dashboard_link"

# Thresholds (options)
CONF_COOL_INDOOR_MIN: Final = "cool_indoor_min"
CONF_COOL_DELTA: Final = "cool_delta"
CONF_DRY_HUMIDITY_MIN: Final = "dry_humidity_min"
CONF_DRY_EXCESS_MIN: Final = "dry_excess_min"
CONF_CLOSE_EXCESS_MAX: Final = "close_excess_max"
CONF_CLOSE_OUTDOOR_MAX: Final = "close_outdoor_max"
CONF_CLOSE_MIN_OPEN: Final = "close_min_open"
CONF_DELAY_ON: Final = "delay_on"
CONF_DELAY_OFF: Final = "delay_off"
CONF_MISSED_MIN_DURATION: Final = "missed_min_duration"
CONF_USEFUL_DROP: Final = "useful_drop"
CONF_SHORT_AIRING_OUTDOOR: Final = "short_airing_outdoor"
CONF_RETURN_DELAY: Final = "return_delay"
CONF_CLEAR_TIME: Final = "clear_time"

DEFAULTS: Final[dict[str, float | int | str]] = {
    CONF_COOL_INDOOR_MIN: 25.0,
    CONF_COOL_DELTA: 2.0,
    CONF_DRY_HUMIDITY_MIN: 60.0,
    CONF_DRY_EXCESS_MIN: 2.0,
    CONF_CLOSE_EXCESS_MAX: 1.0,
    CONF_CLOSE_OUTDOOR_MAX: 18.0,
    CONF_CLOSE_MIN_OPEN: 5,
    CONF_DELAY_ON: 15,
    CONF_DELAY_OFF: 5,
    CONF_MISSED_MIN_DURATION: 15,
    CONF_USEFUL_DROP: 0.5,
    CONF_SHORT_AIRING_OUTDOOR: 10.0,
    CONF_RETURN_DELAY: 10,
    CONF_CLEAR_TIME: "04:00:00",
    CONF_NIGHT_START: "22:00:00",
    CONF_NIGHT_END: "07:00:00",
    CONF_PRESENCE_ZONE: "zone.home",
    CONF_NIGHT_MODE: NIGHT_MODE_TIME,
    CONF_NOTIFY_MODE: NOTIFY_MODE_MOBILE_APP,
}

# Room subentry data
CONF_NAME: Final = "name"
CONF_AREA: Final = "area"
CONF_TEMPERATURE: Final = "temperature"
CONF_HUMIDITY: Final = "humidity"
CONF_ABSOLUTE_HUMIDITY: Final = "absolute_humidity"
CONF_OPENINGS: Final = "openings"

# Reasons and advice
REASON_COOL: Final = "cool"
REASON_DRY: Final = "dry"

ADVICE_OPEN_TO_COOL: Final = "open_to_cool"
ADVICE_OPEN_TO_DRY: Final = "open_to_dry"
ADVICE_CLOSE: Final = "close"
ADVICE_NOTHING: Final = "nothing"
ADVICE_OPTIONS: Final = [
    ADVICE_OPEN_TO_COOL,
    ADVICE_OPEN_TO_DRY,
    ADVICE_CLOSE,
    ADVICE_NOTHING,
]

# Events
EVENT_OPPORTUNITY_STARTED: Final = "airing_opportunity_started"
EVENT_OPPORTUNITY_ENDED: Final = "airing_opportunity_ended"
EVENT_OPENING_CLOSED: Final = "airing_opening_closed"

# Notifications
TAG_PROPOSAL: Final = "airing_proposal"
TAG_CLOSE: Final = "airing_close"
ACTION_OK_PREFIX: Final = "AIRING_OK_"
ACTION_OK_ALL: Final = "AIRING_OK_ALL"
MAX_BUTTONS_PER_ROOM: Final = 3
MOBILE_APP_ACTION_EVENT: Final = "mobile_app_notification_action"

# Services
SERVICE_GET_JOURNAL: Final = "get_journal"
SERVICE_RESET_JOURNAL: Final = "reset_journal"
SERVICE_EVALUATE: Final = "evaluate"

# Storage
STORAGE_VERSION: Final = 1
JOURNAL_MAX_ENTRIES: Final = 200

UPDATE_INTERVAL_SECONDS: Final = 30
STARTUP_GRACE_SECONDS: Final = 120

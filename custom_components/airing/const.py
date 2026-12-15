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
CONF_WIND_GUST: Final = "wind_gust"

CONF_NIGHT_MODE: Final = "night_mode"
NIGHT_MODE_TIME: Final = "time"
NIGHT_MODE_ENTITY: Final = "entity"
CONF_NIGHT_START: Final = "night_start"
CONF_NIGHT_END: Final = "night_end"
CONF_NIGHT_ENTITY: Final = "night_entity"
CONF_NIGHT_VALUES: Final = "night_values"
CONF_DAY_START: Final = "day_start"
CONF_DAY_END: Final = "day_end"
CONF_DAY_VALUES: Final = "day_values"

CONF_NOTIFY_MODE: Final = "notify_mode"
NOTIFY_MODE_MOBILE_APP: Final = "mobile_app"
NOTIFY_MODE_ACTION: Final = "action"
NOTIFY_MODE_PERSISTENT: Final = "persistent"
CONF_NOTIFY_ACTION: Final = "notify_action"
CONF_NOTIFY_DATA: Final = "notify_data"
CONF_DASHBOARD_LINK: Final = "dashboard_link"

# Room: position of the motorized windows for "Open"
CONF_OPEN_POSITION: Final = "open_position"

# Room: motorized windows driven by the room (0.3)
CONF_WINDOW_MODE: Final = "window_mode"
WINDOW_MODE_NOTIFY: Final = "notify"
WINDOW_MODE_AUTOMATIC: Final = "automatic"
WINDOW_MODE_OFF: Final = "off"
WINDOW_MODES: Final = [WINDOW_MODE_NOTIFY, WINDOW_MODE_AUTOMATIC, WINDOW_MODE_OFF]
CONF_AUTO_COVERS: Final = "auto_covers"
CONF_DRY_POSITION: Final = "dry_position"
CONF_COOL_POSITION: Final = "cool_position"
CONF_AUTO_REASONS: Final = "auto_reasons"
CONF_MAX_DURATION: Final = "max_duration"
CONF_MAX_DURATION_COLD: Final = "max_duration_cold"
CONF_BLOCKERS: Final = "blockers"
CONF_BLOCKER_STATES: Final = "blocker_states"
CONF_OPEN_AT_NIGHT: Final = "open_at_night"
CONF_NOTIFY_AUTOMATIC: Final = "notify_automatic"
CONF_NOTIFY_AWAY: Final = "notify_away"
CONF_ROOM_RAIN: Final = "room_rain"

# Thresholds (options)
CONF_COOL_INDOOR_MIN: Final = "cool_indoor_min"
CONF_COOL_DELTA: Final = "cool_delta"
CONF_DRY_HUMIDITY_MIN: Final = "dry_humidity_min"
CONF_DRY_EXCESS_MIN: Final = "dry_excess_min"
CONF_CLOSE_EXCESS_MAX: Final = "close_excess_max"
CONF_CLOSE_OUTDOOR_MAX: Final = "close_outdoor_max"
CONF_CLOSE_MIN_OPEN: Final = "close_min_open"
CONF_CLOSE_PLATEAU: Final = "close_plateau"
CONF_CLOSE_COOL_MARGIN: Final = "close_cool_margin"
CONF_COMFORT_MIN: Final = "comfort_min"
CONF_DELAY_ON: Final = "delay_on"
CONF_DELAY_OFF: Final = "delay_off"
CONF_MISSED_MIN_DURATION: Final = "missed_min_duration"
CONF_USEFUL_DROP: Final = "useful_drop"
CONF_USEFUL_TEMPERATURE_DROP: Final = "useful_temperature_drop"
CONF_SHORT_AIRING_OUTDOOR: Final = "short_airing_outdoor"
CONF_CO2_HIGH: Final = "co2_high"
CONF_CO2_CLOSE: Final = "co2_close"
CONF_USEFUL_CO2_DROP: Final = "useful_co2_drop"
CONF_RETURN_DELAY: Final = "return_delay"
CONF_CLEAR_TIME: Final = "clear_time"

# Forgotten windows (options)
CONF_EXTRA_WINDOWS: Final = "extra_windows"
CONF_FORGOTTEN_RAIN_DELAY: Final = "forgotten_rain_delay"
CONF_FORGOTTEN_COLD_AFTER: Final = "forgotten_cold_after"
CONF_FORGOTTEN_COLD_OUTDOOR: Final = "forgotten_cold_outdoor"
CONF_FORGOTTEN_REMINDER: Final = "forgotten_reminder"
# Cold (1.1, optional): also colder outside than inside by this much (0: off)
CONF_FORGOTTEN_COLD_DELTA: Final = "forgotten_cold_delta"
# Heat coming in (1.1): turned on and off by its switch
CONF_FORGOTTEN_HEAT: Final = "forgotten_heat"
CONF_FORGOTTEN_HEAT_AFTER: Final = "forgotten_heat_after"
CONF_FORGOTTEN_HEAT_DELTA: Final = "forgotten_heat_delta"
CONF_FORGOTTEN_HEAT_INDOOR_MIN: Final = "forgotten_heat_indoor_min"
# Indoor temperature of the windows outside the rooms (empty: mean of the rooms)
CONF_FORGOTTEN_INDOOR_TEMPERATURE: Final = "forgotten_indoor_temperature"

# Night cooling with motorized windows (options)
CONF_COOLING_COVERS: Final = "cooling_covers"
CONF_COOLING_TEMPERATURE: Final = "cooling_temperature"
CONF_COOLING_POSITION: Final = "cooling_position"
CONF_COOLING_START_MIN: Final = "cooling_start_min"
CONF_COOLING_DELTA: Final = "cooling_delta"
CONF_COOLING_STOP_MIN: Final = "cooling_stop_min"
CONF_COOLING_CLOSE_DELTA: Final = "cooling_close_delta"
CONF_GUST_OPEN_MAX: Final = "gust_open_max"
CONF_GUST_CLOSE: Final = "gust_close"

DEFAULTS: Final[dict[str, float | int | str]] = {
    CONF_COOL_INDOOR_MIN: 25.0,
    CONF_COOL_DELTA: 2.0,
    CONF_DRY_HUMIDITY_MIN: 60.0,
    CONF_DRY_EXCESS_MIN: 2.0,
    CONF_CLOSE_EXCESS_MAX: 1.0,
    CONF_CLOSE_OUTDOOR_MAX: 18.0,
    CONF_CLOSE_MIN_OPEN: 5,
    CONF_CLOSE_PLATEAU: 0.2,
    CONF_CLOSE_COOL_MARGIN: 2.0,
    CONF_COMFORT_MIN: 18.0,
    CONF_DELAY_ON: 15,
    CONF_DELAY_OFF: 5,
    CONF_MISSED_MIN_DURATION: 15,
    CONF_USEFUL_DROP: 0.5,
    CONF_USEFUL_TEMPERATURE_DROP: 0.5,
    CONF_SHORT_AIRING_OUTDOOR: 10.0,
    CONF_CO2_HIGH: 1000.0,
    CONF_CO2_CLOSE: 800.0,
    CONF_USEFUL_CO2_DROP: 200.0,
    CONF_RETURN_DELAY: 10,
    CONF_CLEAR_TIME: "04:00:00",
    CONF_DAY_START: "08:00:00",
    CONF_DAY_END: "20:00:00",
    CONF_FORGOTTEN_RAIN_DELAY: 2,
    CONF_FORGOTTEN_COLD_AFTER: 30,
    CONF_FORGOTTEN_COLD_OUTDOOR: 15.0,
    CONF_FORGOTTEN_REMINDER: 60,
    CONF_FORGOTTEN_COLD_DELTA: 0.0,
    CONF_FORGOTTEN_HEAT_AFTER: 15,
    CONF_FORGOTTEN_HEAT_DELTA: 1.0,
    CONF_FORGOTTEN_HEAT_INDOOR_MIN: 24.0,
    CONF_COOLING_POSITION: 25,
    CONF_COOLING_START_MIN: 23.0,
    CONF_COOLING_DELTA: 2.0,
    CONF_COOLING_STOP_MIN: 21.0,
    CONF_COOLING_CLOSE_DELTA: 0.5,
    CONF_GUST_OPEN_MAX: 30.0,
    CONF_GUST_CLOSE: 40.0,
    CONF_OPEN_POSITION: 100,
    CONF_MAX_DURATION: 30,
    CONF_MAX_DURATION_COLD: 10,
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
# Room CO2 sensors (optional, 1.0): the highest value counts.
CONF_CO2: Final = "co2"
# Room CONF_PERSONS: authorized people of the room (empty: the global ones)

# Reasons and advice
REASON_COOL: Final = "cool"
REASON_DRY: Final = "dry"
REASON_CO2: Final = "co2"

ADVICE_OPEN_TO_COOL: Final = "open_to_cool"
ADVICE_OPEN_TO_DRY: Final = "open_to_dry"
ADVICE_OPEN_TO_VENTILATE: Final = "open_to_ventilate"
ADVICE_CLOSE: Final = "close"
ADVICE_NOTHING: Final = "nothing"
# Why the room can be closed (attribute close_reason of the advice sensor)
CLOSE_REASON_RAIN: Final = "rain"
CLOSE_REASON_DRIED: Final = "dried"
CLOSE_REASON_HUMIDITY_BACK: Final = "humidity_back"
CLOSE_REASON_DRY_PLATEAU: Final = "dry_plateau"
CLOSE_REASON_COOLED: Final = "cooled"
CLOSE_REASON_OUTDOOR_WARMER: Final = "outdoor_warmer"
CLOSE_REASON_COOL_PLATEAU: Final = "cool_plateau"
CLOSE_REASON_ROOM_COLD: Final = "room_cold"
CLOSE_REASON_TOO_LONG: Final = "too_long"
CLOSE_REASON_CO2_LOW: Final = "co2_low"
CLOSE_REASON_CO2_PLATEAU: Final = "co2_plateau"
CLOSE_REASONS: Final = [
    CLOSE_REASON_RAIN,
    CLOSE_REASON_DRIED,
    CLOSE_REASON_HUMIDITY_BACK,
    CLOSE_REASON_DRY_PLATEAU,
    CLOSE_REASON_COOLED,
    CLOSE_REASON_OUTDOOR_WARMER,
    CLOSE_REASON_COOL_PLATEAU,
    CLOSE_REASON_ROOM_COLD,
    CLOSE_REASON_TOO_LONG,
    CLOSE_REASON_CO2_LOW,
    CLOSE_REASON_CO2_PLATEAU,
]

ADVICE_OPTIONS: Final = [
    ADVICE_OPEN_TO_COOL,
    ADVICE_OPEN_TO_DRY,
    ADVICE_OPEN_TO_VENTILATE,
    ADVICE_CLOSE,
    ADVICE_NOTHING,
]

# Events
EVENT_OPPORTUNITY_STARTED: Final = "airing_opportunity_started"
EVENT_OPPORTUNITY_ENDED: Final = "airing_opportunity_ended"
EVENT_OPENING_CLOSED: Final = "airing_opening_closed"
EVENT_WINDOW_FORGOTTEN: Final = "airing_window_forgotten"
EVENT_NIGHT_COOLING_OPENED: Final = "airing_night_cooling_opened"
EVENT_NIGHT_COOLING_CLOSED: Final = "airing_night_cooling_closed"
EVENT_WINDOWS_OPENED: Final = "airing_windows_opened"
EVENT_SAFETY_CLOSED: Final = "airing_safety_closed"
EVENT_WINDOWS_CLOSED: Final = "airing_windows_closed"

# Why the windows opened automatically by a room were closed
AUTO_CLOSE_ADVICE: Final = "close_advice"
AUTO_CLOSE_MAX_DURATION: Final = "max_duration"
AUTO_CLOSE_NIGHT: Final = "night"
AUTO_CLOSE_BLOCKED: Final = "blocked"
AUTO_CLOSE_RAIN: Final = "rain"
AUTO_CLOSE_WIND: Final = "wind"
AUTO_CLOSE_MANUAL: Final = "manual"
AUTO_CLOSE_DISABLED: Final = "disabled"
AUTO_CLOSE_HEAT_IN: Final = "heat_in"
AUTO_CLOSE_REASONS: Final = [
    AUTO_CLOSE_ADVICE,
    AUTO_CLOSE_MAX_DURATION,
    AUTO_CLOSE_NIGHT,
    AUTO_CLOSE_BLOCKED,
    AUTO_CLOSE_RAIN,
    AUTO_CLOSE_WIND,
    AUTO_CLOSE_MANUAL,
    AUTO_CLOSE_DISABLED,
    AUTO_CLOSE_HEAT_IN,
]

# Notifications
TAG_PROPOSAL: Final = "airing_proposal"
TAG_CLOSE: Final = "airing_close"
TAG_FORGOTTEN: Final = "airing_forgotten"
TAG_COOLING: Final = "airing_cooling"
# One notification per room for its automatic openings: "opened" is replaced
# by "closed". Not the proposal tag, which lists several rooms.
TAG_AUTO_PREFIX: Final = "airing_auto_"
ACTION_PREFIX: Final = "AIRING_"
ACTION_OK_PREFIX: Final = "AIRING_OK_"
ACTION_OK_ALL: Final = "AIRING_OK_ALL"
ACTION_OPEN_PREFIX: Final = "AIRING_OPEN_"
ACTION_OPEN_ALL: Final = "AIRING_OPEN_ALL"
ACTION_CLOSE_PREFIX: Final = "AIRING_CLOSE_"
ACTION_CLOSE_ALL: Final = "AIRING_CLOSE_ALL"
# Close the motorized windows letting the heat in (forgotten windows).
# Not under ACTION_CLOSE_PREFIX, which is followed by a room id.
ACTION_CLOSE_HEAT: Final = "AIRING_HEAT_CLOSE"
MAX_BUTTONS_PER_ROOM: Final = 3
# Android shows at most 3 buttons on a notification.
MAX_BUTTONS: Final = 3
MOBILE_APP_ACTION_EVENT: Final = "mobile_app_notification_action"

# Services
SERVICE_GET_JOURNAL: Final = "get_journal"
SERVICE_RESET_JOURNAL: Final = "reset_journal"
SERVICE_EVALUATE: Final = "evaluate"
SERVICE_OPEN_WINDOWS: Final = "open_windows"
SERVICE_CLOSE_WINDOWS: Final = "close_windows"

# Dispatcher signal sent after each evaluation (Lovelace cards)
SIGNAL_UPDATED: Final = f"{DOMAIN}_updated"

# Storage
STORAGE_VERSION: Final = 1
JOURNAL_MAX_ENTRIES: Final = 200

UPDATE_INTERVAL_SECONDS: Final = 30
STARTUP_GRACE_SECONDS: Final = 120
# A cover still open this long after a close command is left alone
# (obstacle or failure): it is not commanded again before this delay.
COVER_RETRY_SECONDS: Final = 600
# A window opened automatically is managed by hand once its position differs
# from the commanded one by more than this (in %).
AUTO_POSITION_TOLERANCE: Final = 5
# After an automatic close, the room is not opened again before this delay
# (no open/close loop while the opportunity lasts).
AUTO_REST_SECONDS: Final = 1800

# Night cooling close reasons
COOLING_REASON_RAIN: Final = "rain"
COOLING_REASON_WIND: Final = "wind"
COOLING_REASON_WARM_OUTSIDE: Final = "warm_outside"
COOLING_REASON_COOL_ENOUGH: Final = "cool_enough"
COOLING_REASON_DAY: Final = "day"
COOLING_REASON_DISABLED: Final = "disabled"

FORGOTTEN_RAIN: Final = "rain"
FORGOTTEN_COLD: Final = "cold"
FORGOTTEN_HEAT: Final = "heat"
FORGOTTEN_REASONS: Final = [FORGOTTEN_RAIN, FORGOTTEN_COLD, FORGOTTEN_HEAT]

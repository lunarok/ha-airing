"""Config flow, options flow and room subentries of the Airing integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
import voluptuous as vol

from .const import (
    CONF_ABSOLUTE_HUMIDITY,
    CONF_AREA,
    CONF_CLEAR_TIME,
    CONF_CLOSE_COOL_MARGIN,
    CONF_CLOSE_EXCESS_MAX,
    CONF_CLOSE_MIN_OPEN,
    CONF_CLOSE_OUTDOOR_MAX,
    CONF_CLOSE_PLATEAU,
    CONF_COMFORT_MIN,
    CONF_COOL_DELTA,
    CONF_COOL_INDOOR_MIN,
    CONF_COOLING_CLOSE_DELTA,
    CONF_COOLING_COVERS,
    CONF_COOLING_DELTA,
    CONF_COOLING_POSITION,
    CONF_COOLING_START_MIN,
    CONF_COOLING_STOP_MIN,
    CONF_COOLING_TEMPERATURE,
    CONF_DASHBOARD_LINK,
    CONF_DAY_END,
    CONF_DAY_START,
    CONF_DAY_VALUES,
    CONF_DELAY_OFF,
    CONF_DELAY_ON,
    CONF_DRY_EXCESS_MIN,
    CONF_DRY_HUMIDITY_MIN,
    CONF_EXTRA_WINDOWS,
    CONF_FORGOTTEN_COLD_AFTER,
    CONF_FORGOTTEN_COLD_OUTDOOR,
    CONF_FORGOTTEN_RAIN_DELAY,
    CONF_FORGOTTEN_REMINDER,
    CONF_GUST_CLOSE,
    CONF_GUST_OPEN_MAX,
    CONF_HUMIDITY,
    CONF_MISSED_MIN_DURATION,
    CONF_NAME,
    CONF_NIGHT_END,
    CONF_NIGHT_ENTITY,
    CONF_NIGHT_MODE,
    CONF_NIGHT_START,
    CONF_NIGHT_VALUES,
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_DATA,
    CONF_NOTIFY_MODE,
    CONF_OPEN_POSITION,
    CONF_OPENINGS,
    CONF_OUTDOOR_ABSOLUTE_HUMIDITY,
    CONF_OUTDOOR_HUMIDITY,
    CONF_OUTDOOR_TEMPERATURE,
    CONF_PERSONS,
    CONF_PRESENCE_ZONE,
    CONF_RAIN,
    CONF_RETURN_DELAY,
    CONF_SHORT_AIRING_OUTDOOR,
    CONF_TEMPERATURE,
    CONF_USEFUL_DROP,
    CONF_WIND_GUST,
    DEFAULTS,
    DOMAIN,
    NIGHT_MODE_ENTITY,
    NIGHT_MODE_TIME,
    NOTIFY_MODE_ACTION,
    NOTIFY_MODE_MOBILE_APP,
    NOTIFY_MODE_PERSISTENT,
    SUBENTRY_ROOM,
)

TITLE = "Airing"


def _entities(
    domain: str | list[str], device_class: str | None = None
) -> selector.EntitySelector:
    config = selector.EntitySelectorConfig(domain=domain, multiple=True)
    if device_class:
        config = selector.EntitySelectorConfig(
            domain=domain, device_class=device_class, multiple=True
        )
    return selector.EntitySelector(config)


def _number(
    minimum: float, maximum: float, step: float, unit: str
) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            unit_of_measurement=unit,
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _sensors_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_OUTDOOR_TEMPERATURE,
                default=values.get(CONF_OUTDOOR_TEMPERATURE, []),
            ): _entities("sensor", "temperature"),
            vol.Optional(
                CONF_OUTDOOR_HUMIDITY, default=values.get(CONF_OUTDOOR_HUMIDITY, [])
            ): _entities("sensor", "humidity"),
            vol.Optional(
                CONF_OUTDOOR_ABSOLUTE_HUMIDITY,
                default=values.get(CONF_OUTDOOR_ABSOLUTE_HUMIDITY, []),
            ): _entities("sensor"),
            vol.Optional(CONF_RAIN, default=values.get(CONF_RAIN, [])): _entities(
                "binary_sensor"
            ),
            vol.Optional(
                CONF_WIND_GUST, default=values.get(CONF_WIND_GUST, [])
            ): _entities("sensor"),
            vol.Optional(CONF_PERSONS, default=values.get(CONF_PERSONS, [])): _entities(
                "person"
            ),
            vol.Required(
                CONF_PRESENCE_ZONE,
                default=values.get(CONF_PRESENCE_ZONE, DEFAULTS[CONF_PRESENCE_ZONE]),
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="zone")),
        }
    )


def _validate_sensors(user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not user_input.get(CONF_OUTDOOR_TEMPERATURE):
        errors[CONF_OUTDOOR_TEMPERATURE] = "temperature_required"
    if not user_input.get(CONF_OUTDOOR_HUMIDITY) and not user_input.get(
        CONF_OUTDOOR_ABSOLUTE_HUMIDITY
    ):
        errors[CONF_OUTDOOR_HUMIDITY] = "humidity_required"
    return errors


def _night_mode_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_NIGHT_MODE,
                default=values.get(CONF_NIGHT_MODE, DEFAULTS[CONF_NIGHT_MODE]),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[NIGHT_MODE_TIME, NIGHT_MODE_ENTITY],
                    translation_key=CONF_NIGHT_MODE,
                )
            )
        }
    )


def _night_time_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_NIGHT_START,
                default=values.get(CONF_NIGHT_START, DEFAULTS[CONF_NIGHT_START]),
            ): selector.TimeSelector(),
            vol.Required(
                CONF_NIGHT_END,
                default=values.get(CONF_NIGHT_END, DEFAULTS[CONF_NIGHT_END]),
            ): selector.TimeSelector(),
            vol.Required(
                CONF_DAY_START,
                default=values.get(CONF_DAY_START, DEFAULTS[CONF_DAY_START]),
            ): selector.TimeSelector(),
            vol.Required(
                CONF_DAY_END,
                default=values.get(CONF_DAY_END, DEFAULTS[CONF_DAY_END]),
            ): selector.TimeSelector(),
        }
    )


def _night_entity_schema(values: dict[str, Any]) -> vol.Schema:
    entity_key = (
        vol.Required(CONF_NIGHT_ENTITY, default=values[CONF_NIGHT_ENTITY])
        if values.get(CONF_NIGHT_ENTITY)
        else vol.Required(CONF_NIGHT_ENTITY)
    )
    return vol.Schema(
        {
            entity_key: selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["input_select", "select", "sensor", "input_text"]
                )
            ),
            vol.Required(
                CONF_NIGHT_VALUES, default=values.get(CONF_NIGHT_VALUES, [])
            ): selector.TextSelector(selector.TextSelectorConfig(multiple=True)),
            vol.Optional(
                CONF_DAY_VALUES, default=values.get(CONF_DAY_VALUES, [])
            ): selector.TextSelector(selector.TextSelectorConfig(multiple=True)),
        }
    )


def _notify_schema(values: dict[str, Any]) -> vol.Schema:
    schema: dict[Any, Any] = {
        vol.Required(
            CONF_NOTIFY_MODE,
            default=values.get(CONF_NOTIFY_MODE, DEFAULTS[CONF_NOTIFY_MODE]),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    NOTIFY_MODE_MOBILE_APP,
                    NOTIFY_MODE_ACTION,
                    NOTIFY_MODE_PERSISTENT,
                ],
                translation_key=CONF_NOTIFY_MODE,
            )
        ),
        vol.Optional(
            CONF_NOTIFY_ACTION,
            description={"suggested_value": values.get(CONF_NOTIFY_ACTION)},
        ): selector.TextSelector(),
        vol.Optional(
            CONF_NOTIFY_DATA,
            description={"suggested_value": values.get(CONF_NOTIFY_DATA)},
        ): selector.ObjectSelector(),
        vol.Optional(
            CONF_DASHBOARD_LINK,
            description={"suggested_value": values.get(CONF_DASHBOARD_LINK)},
        ): selector.TextSelector(),
    }
    return vol.Schema(schema)


def _validate_notify(hass: HomeAssistant, user_input: dict[str, Any]) -> dict[str, str]:
    errors: dict[str, str] = {}
    if user_input.get(CONF_NOTIFY_MODE) == NOTIFY_MODE_ACTION:
        action = (user_input.get(CONF_NOTIFY_ACTION) or "").strip()
        domain, _, service = action.partition(".")
        if not action:
            errors[CONF_NOTIFY_ACTION] = "action_required"
        elif not service or not hass.services.has_service(domain, service):
            errors[CONF_NOTIFY_ACTION] = "unknown_action"
    data = user_input.get(CONF_NOTIFY_DATA)
    if data is not None and not isinstance(data, dict):
        errors[CONF_NOTIFY_DATA] = "invalid_data"
    return errors


def _clean_notify(user_input: dict[str, Any]) -> dict[str, Any]:
    cleaned = dict(user_input)
    for key in (CONF_NOTIFY_ACTION, CONF_DASHBOARD_LINK):
        if key in cleaned:
            cleaned[key] = (cleaned[key] or "").strip()
    for key in (CONF_NOTIFY_ACTION, CONF_NOTIFY_DATA, CONF_DASHBOARD_LINK):
        if not cleaned.get(key):
            cleaned.pop(key, None)
    return cleaned


THRESHOLD_FIELDS: list[tuple[str, selector.Selector]] = [
    (CONF_COOL_INDOOR_MIN, _number(15, 35, 0.5, "°C")),
    (CONF_COOL_DELTA, _number(0, 10, 0.5, "°C")),
    (CONF_DRY_HUMIDITY_MIN, _number(30, 95, 1, "%")),
    (CONF_DRY_EXCESS_MIN, _number(0, 10, 0.1, "g/m³")),
    (CONF_CLOSE_EXCESS_MAX, _number(0, 10, 0.1, "g/m³")),
    (CONF_CLOSE_OUTDOOR_MAX, _number(-10, 35, 0.5, "°C")),
    (CONF_CLOSE_MIN_OPEN, _number(0, 120, 1, "min")),
    (CONF_CLOSE_PLATEAU, _number(0, 2, 0.05, "g/m³")),
    (CONF_CLOSE_COOL_MARGIN, _number(0, 10, 0.5, "°C")),
    (CONF_COMFORT_MIN, _number(10, 25, 0.5, "°C")),
    (CONF_DELAY_ON, _number(0, 120, 1, "min")),
    (CONF_DELAY_OFF, _number(0, 120, 1, "min")),
    (CONF_MISSED_MIN_DURATION, _number(0, 240, 1, "min")),
    (CONF_USEFUL_DROP, _number(0, 5, 0.1, "g/m³")),
    (CONF_SHORT_AIRING_OUTDOOR, _number(-10, 30, 0.5, "°C")),
    (CONF_RETURN_DELAY, _number(0, 120, 1, "min")),
]


def _thresholds_schema(values: dict[str, Any]) -> vol.Schema:
    schema: dict[Any, Any] = {
        vol.Required(key, default=values.get(key, DEFAULTS[key])): field
        for key, field in THRESHOLD_FIELDS
    }
    schema[
        vol.Required(
            CONF_CLEAR_TIME,
            default=values.get(CONF_CLEAR_TIME, DEFAULTS[CONF_CLEAR_TIME]),
        )
    ] = selector.TimeSelector()
    return vol.Schema(schema)


FORGOTTEN_FIELDS: list[tuple[str, selector.Selector]] = [
    (CONF_FORGOTTEN_RAIN_DELAY, _number(0, 60, 1, "min")),
    (CONF_FORGOTTEN_COLD_AFTER, _number(0, 240, 1, "min")),
    (CONF_FORGOTTEN_COLD_OUTDOOR, _number(-20, 30, 0.5, "°C")),
    (CONF_FORGOTTEN_REMINDER, _number(5, 720, 5, "min")),
]

COOLING_FIELDS: list[tuple[str, selector.Selector]] = [
    (CONF_COOLING_POSITION, _number(1, 100, 1, "%")),
    (CONF_COOLING_START_MIN, _number(15, 35, 0.5, "°C")),
    (CONF_COOLING_DELTA, _number(0, 10, 0.5, "°C")),
    (CONF_COOLING_STOP_MIN, _number(10, 30, 0.5, "°C")),
    (CONF_COOLING_CLOSE_DELTA, _number(-5, 10, 0.5, "°C")),
    (CONF_GUST_OPEN_MAX, _number(0, 150, 1, "km/h")),
    (CONF_GUST_CLOSE, _number(0, 150, 1, "km/h")),
]


def _fields_schema(
    values: dict[str, Any], fields: list[tuple[str, selector.Selector]]
) -> dict[Any, Any]:
    return {
        vol.Required(key, default=values.get(key, DEFAULTS[key])): field
        for key, field in fields
    }


def _forgotten_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(
                CONF_EXTRA_WINDOWS, default=values.get(CONF_EXTRA_WINDOWS, [])
            ): _entities("binary_sensor"),
            **_fields_schema(values, FORGOTTEN_FIELDS),
        }
    )


def _cooling_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Optional(
                CONF_COOLING_COVERS, default=values.get(CONF_COOLING_COVERS, [])
            ): _entities("cover"),
            vol.Optional(
                CONF_COOLING_TEMPERATURE,
                default=values.get(CONF_COOLING_TEMPERATURE, []),
            ): _entities("sensor", "temperature"),
            **_fields_schema(values, COOLING_FIELDS),
        }
    )


def _validate_cooling(user_input: dict[str, Any]) -> dict[str, str]:
    if user_input.get(CONF_COOLING_COVERS) and not user_input.get(
        CONF_COOLING_TEMPERATURE
    ):
        return {CONF_COOLING_TEMPERATURE: "temperature_required"}
    if user_input[CONF_GUST_CLOSE] < user_input[CONF_GUST_OPEN_MAX]:
        return {CONF_GUST_CLOSE: "gust_close_too_low"}
    if user_input[CONF_COOLING_STOP_MIN] >= user_input[CONF_COOLING_START_MIN]:
        return {CONF_COOLING_STOP_MIN: "stop_above_start"}
    return {}


def _validate_night_time(user_input: dict[str, Any]) -> dict[str, str]:
    if user_input[CONF_NIGHT_START] == user_input[CONF_NIGHT_END]:
        return {"base": "invalid_night_range"}
    if user_input.get(CONF_DAY_START) == user_input.get(CONF_DAY_END):
        return {"base": "invalid_day_range"}
    return {}


def _validate_night_entity(user_input: dict[str, Any]) -> dict[str, str]:
    values = [v.strip() for v in user_input.get(CONF_NIGHT_VALUES, []) if v.strip()]
    if not values:
        return {CONF_NIGHT_VALUES: "night_values_required"}
    user_input[CONF_NIGHT_VALUES] = values
    user_input[CONF_DAY_VALUES] = [
        v.strip() for v in user_input.get(CONF_DAY_VALUES, []) if v.strip()
    ]
    if set(values) & set(user_input[CONF_DAY_VALUES]):
        return {CONF_DAY_VALUES: "day_night_overlap"}
    return {}


class AiringConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create the Airing entry."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self._options: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AiringOptionsFlow:
        """Return the options flow."""
        return AiringOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Return the subentries: rooms."""
        return {SUBENTRY_ROOM: RoomSubentryFlow}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Outdoor sensors and presence."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_sensors(user_input)
            if not errors:
                self._options.update(user_input)
                return await self.async_step_night()
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                _sensors_schema({}), user_input or {}
            ),
            errors=errors,
        )

    async def async_step_night(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose how night is known."""
        if user_input is not None:
            self._options.update(user_input)
            if user_input[CONF_NIGHT_MODE] == NIGHT_MODE_ENTITY:
                return await self.async_step_night_entity()
            return await self.async_step_night_time()
        return self.async_show_form(
            step_id="night", data_schema=_night_mode_schema(self._options)
        )

    async def async_step_night_time(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Night as a time range."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_night_time(user_input)
            if not errors:
                self._options.update(user_input)
                return await self.async_step_notifications()
        return self.async_show_form(
            step_id="night_time",
            data_schema=_night_time_schema(self._options),
            errors=errors,
        )

    async def async_step_night_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Night from an entity."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_night_entity(user_input)
            if not errors:
                self._options.update(user_input)
                return await self.async_step_notifications()
        return self.async_show_form(
            step_id="night_entity",
            data_schema=_night_entity_schema(user_input or self._options),
            errors=errors,
        )

    async def async_step_notifications(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """How to notify."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_notify(self.hass, user_input)
            if not errors:
                self._options.update(_clean_notify(user_input))
                return self.async_create_entry(
                    title=TITLE, data={}, options=self._options
                )
        return self.async_show_form(
            step_id="notifications",
            data_schema=_notify_schema(user_input or self._options),
            errors=errors,
        )


class AiringOptionsFlow(OptionsFlow):
    """Change the settings of the entry."""

    def __init__(self) -> None:
        """Initialize."""
        self._options: dict[str, Any] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose what to change."""
        self._options = dict(self.config_entry.options)
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "sensors",
                "night",
                "notifications",
                "thresholds",
                "forgotten",
                "cooling",
            ],
        )

    def _save(self, changes: dict[str, Any]) -> ConfigFlowResult:
        self._options.update(changes)
        return self.async_create_entry(data=self._options)

    async def async_step_sensors(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Outdoor sensors and presence."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_sensors(user_input)
            if not errors:
                return self._save(user_input)
        return self.async_show_form(
            step_id="sensors",
            data_schema=_sensors_schema(user_input or self._options),
            errors=errors,
        )

    async def async_step_night(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose how night is known."""
        if user_input is not None:
            self._options.update(user_input)
            if user_input[CONF_NIGHT_MODE] == NIGHT_MODE_ENTITY:
                return await self.async_step_night_entity()
            return await self.async_step_night_time()
        return self.async_show_form(
            step_id="night", data_schema=_night_mode_schema(self._options)
        )

    async def async_step_night_time(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Night as a time range."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_night_time(user_input)
            if not errors:
                return self._save(user_input)
        return self.async_show_form(
            step_id="night_time",
            data_schema=_night_time_schema(self._options),
            errors=errors,
        )

    async def async_step_night_entity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Night from an entity."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_night_entity(user_input)
            if not errors:
                return self._save(user_input)
        return self.async_show_form(
            step_id="night_entity",
            data_schema=_night_entity_schema(user_input or self._options),
            errors=errors,
        )

    async def async_step_notifications(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """How to notify."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_notify(self.hass, user_input)
            if not errors:
                for key in (CONF_NOTIFY_ACTION, CONF_NOTIFY_DATA, CONF_DASHBOARD_LINK):
                    self._options.pop(key, None)
                return self._save(_clean_notify(user_input))
        return self.async_show_form(
            step_id="notifications",
            data_schema=_notify_schema(user_input or self._options),
            errors=errors,
        )

    async def async_step_thresholds(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Thresholds and delays."""
        if user_input is not None:
            return self._save(user_input)
        return self.async_show_form(
            step_id="thresholds", data_schema=_thresholds_schema(self._options)
        )

    async def async_step_forgotten(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Forgotten windows."""
        if user_input is not None:
            return self._save(user_input)
        return self.async_show_form(
            step_id="forgotten", data_schema=_forgotten_schema(self._options)
        )

    async def async_step_cooling(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Night cooling with motorized windows."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _validate_cooling(user_input)
            if not errors:
                return self._save(user_input)
        return self.async_show_form(
            step_id="cooling",
            data_schema=_cooling_schema(user_input or self._options),
            errors=errors,
        )


def _room_schema(values: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=values.get(CONF_NAME, vol.UNDEFINED)): (
                selector.TextSelector()
            ),
            vol.Optional(
                CONF_AREA, description={"suggested_value": values.get(CONF_AREA)}
            ): selector.AreaSelector(),
            vol.Required(
                CONF_TEMPERATURE, default=values.get(CONF_TEMPERATURE, [])
            ): _entities("sensor", "temperature"),
            vol.Required(CONF_HUMIDITY, default=values.get(CONF_HUMIDITY, [])): (
                _entities("sensor", "humidity")
            ),
            vol.Optional(
                CONF_ABSOLUTE_HUMIDITY, default=values.get(CONF_ABSOLUTE_HUMIDITY, [])
            ): _entities("sensor"),
            vol.Optional(CONF_OPENINGS, default=values.get(CONF_OPENINGS, [])): (
                _entities(["binary_sensor", "cover"])
            ),
            vol.Required(
                CONF_OPEN_POSITION,
                default=values.get(CONF_OPEN_POSITION, DEFAULTS[CONF_OPEN_POSITION]),
            ): _number(1, 100, 1, "%"),
            vol.Optional(CONF_PERSONS, default=values.get(CONF_PERSONS, [])): (
                _entities("person")
            ),
        }
    )


class RoomSubentryFlow(ConfigSubentryFlow):
    """Add or change a room."""

    def _validate(
        self, user_input: dict[str, Any], current_id: str | None = None
    ) -> dict[str, str]:
        errors: dict[str, str] = {}
        name = user_input[CONF_NAME].strip()
        user_input[CONF_NAME] = name
        if not name:
            errors[CONF_NAME] = "name_required"
        for subentry_id, subentry in self._get_entry().subentries.items():
            if subentry_id != current_id and subentry.title.lower() == name.lower():
                errors[CONF_NAME] = "name_exists"
        if not user_input.get(CONF_TEMPERATURE):
            errors[CONF_TEMPERATURE] = "temperature_required"
        if not user_input.get(CONF_HUMIDITY):
            errors[CONF_HUMIDITY] = "humidity_required"
        return errors

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a room."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._validate(user_input)
            if not errors:
                return self.async_create_entry(
                    title=user_input[CONF_NAME], data=user_input
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_room_schema(user_input or {}),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Change a room."""
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = self._validate(user_input, subentry.subentry_id)
            if not errors:
                return self.async_update_and_abort(
                    self._get_entry(),
                    subentry,
                    title=user_input[CONF_NAME],
                    data=user_input,
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_room_schema(user_input or dict(subentry.data)),
            errors=errors,
        )

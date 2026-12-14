"""Send and clear notifications through the configured channel."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, TemplateError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.template import Template
from homeassistant.util import slugify

from .const import (
    CONF_DASHBOARD_LINK,
    CONF_NOTIFY_ACTION,
    CONF_NOTIFY_DATA,
    CONF_NOTIFY_MODE,
    DEFAULTS,
    NOTIFY_MODE_ACTION,
    NOTIFY_MODE_MOBILE_APP,
    NOTIFY_MODE_PERSISTENT,
)

_LOGGER = logging.getLogger(__name__)


def notify_services_for_person(hass: HomeAssistant, person_id: str) -> list[str]:
    """Return the mobile_app notify services of a person's phones."""
    state = hass.states.get(person_id)
    if state is None:
        return []
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)
    services: list[str] = []
    for tracker_id in state.attributes.get("device_trackers", []):
        entry = ent_reg.async_get(tracker_id)
        if entry is None or entry.platform != "mobile_app" or not entry.device_id:
            continue
        device = dev_reg.async_get(entry.device_id)
        if device is None:
            continue
        name = device.name_by_user or device.name
        if not name:
            continue
        service = f"mobile_app_{slugify(name)}"
        if hass.services.has_service("notify", service) and service not in services:
            services.append(service)
    return services


def _render(hass: HomeAssistant, value: Any, variables: dict[str, Any]) -> Any:
    """Render a template structure (dict, list or string)."""
    if isinstance(value, dict):
        return {key: _render(hass, item, variables) for key, item in value.items()}
    if isinstance(value, list):
        return [_render(hass, item, variables) for item in value]
    if isinstance(value, str):
        return Template(value, hass).async_render(variables)
    return value


class Notifier:
    """Deliver the integration's notifications."""

    def __init__(self, hass: HomeAssistant, options: dict[str, Any]) -> None:
        """Initialize."""
        self.hass = hass
        self.mode: str = options.get(CONF_NOTIFY_MODE, DEFAULTS[CONF_NOTIFY_MODE])
        self.action: str | None = options.get(CONF_NOTIFY_ACTION) or None
        self.data_template: Any = options.get(CONF_NOTIFY_DATA) or None
        self.link: str | None = options.get(CONF_DASHBOARD_LINK) or None

    def services_for(self, persons: list[str]) -> list[str]:
        """Return the notify services of these persons."""
        services: list[str] = []
        for person in persons:
            for service in notify_services_for_person(self.hass, person):
                if service not in services:
                    services.append(service)
        return services

    async def async_send(
        self,
        *,
        tag: str,
        title: str,
        message: str,
        recipients: list[str],
        actions: list[dict[str, str]] | None = None,
    ) -> None:
        """Send (or replace) the notification identified by tag."""
        await self._deliver(
            tag=tag,
            title=title,
            message=message,
            recipients=recipients,
            actions=actions or [],
            clear=False,
        )

    async def async_clear(self, *, tag: str, recipients: list[str]) -> None:
        """Remove the notification identified by tag."""
        await self._deliver(
            tag=tag, title="", message="", recipients=recipients, actions=[], clear=True
        )

    async def _deliver(
        self,
        *,
        tag: str,
        title: str,
        message: str,
        recipients: list[str],
        actions: list[dict[str, str]],
        clear: bool,
    ) -> None:
        try:
            if self.mode == NOTIFY_MODE_ACTION and self.action:
                await self._call_action(
                    tag=tag,
                    title=title,
                    message=message,
                    recipients=recipients,
                    actions=actions,
                    clear=clear,
                )
            elif self.mode == NOTIFY_MODE_MOBILE_APP:
                await self._mobile_app(
                    tag=tag,
                    title=title,
                    message=message,
                    recipients=recipients,
                    actions=actions,
                    clear=clear,
                )
            elif self.mode == NOTIFY_MODE_PERSISTENT:
                self._persistent(tag=tag, title=title, message=message, clear=clear)
        except (HomeAssistantError, TemplateError, ValueError) as err:
            _LOGGER.warning("Airing notification %s failed: %s", tag, err)

    def _persistent(self, *, tag: str, title: str, message: str, clear: bool) -> None:
        if clear:
            persistent_notification.async_dismiss(self.hass, tag)
            return
        if self.link:
            message = f"{message}\n\n[{title}]({self.link})"
        persistent_notification.async_create(
            self.hass, message, title=title, notification_id=tag
        )

    async def _mobile_app(
        self,
        *,
        tag: str,
        title: str,
        message: str,
        recipients: list[str],
        actions: list[dict[str, str]],
        clear: bool,
    ) -> None:
        services = self.services_for(recipients)
        if not services:
            # Nobody can be reached on a phone: fall back to Home Assistant.
            self._persistent(tag=tag, title=title, message=message, clear=clear)
            return
        if clear:
            persistent_notification.async_dismiss(self.hass, tag)
        for service in services:
            if clear:
                payload: dict[str, Any] = {
                    "message": "clear_notification",
                    "data": {"tag": tag},
                }
            else:
                data: dict[str, Any] = {"tag": tag}
                if self.link:
                    data["url"] = self.link
                    data["clickAction"] = self.link
                if actions:
                    data["actions"] = actions
                payload = {"title": title, "message": message, "data": data}
            await self.hass.services.async_call("notify", service, payload)

    async def _call_action(
        self,
        *,
        tag: str,
        title: str,
        message: str,
        recipients: list[str],
        actions: list[dict[str, str]],
        clear: bool,
    ) -> None:
        assert self.action is not None
        domain, _, service = self.action.partition(".")
        variables: dict[str, Any] = {
            "title": title,
            "message": message,
            "tag": tag,
            "link": self.link or "",
            "clear": clear,
            "actions": actions,
            "recipients": recipients,
            "notify_services": self.services_for(recipients),
        }
        if self.data_template:
            data = _render(self.hass, self.data_template, variables)
        else:
            data = variables
        await self.hass.services.async_call(domain, service, data)

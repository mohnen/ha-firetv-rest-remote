"""Remote platform for Fire TV REST Remote."""

from __future__ import annotations

from typing import Any

from homeassistant.components.remote import RemoteEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FireTVRestRemoteConfigEntry
from .api import InjectConnectionError
from .const import DOMAIN
from .device import FireTVDevice


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FireTVRestRemoteConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the remote entity."""
    async_add_entities([FireTVRemoteEntity(entry)])


class FireTVRemoteEntity(RemoteEntity):
    """A remote that sends keys to a Fire TV's inject daemon."""

    _attr_has_entity_name = True
    _attr_name = "Remote"
    _attr_should_poll = False

    def __init__(self, entry: FireTVRestRemoteConfigEntry) -> None:
        """Initialise the entity."""
        self._device: FireTVDevice = entry.runtime_data
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Fire TV ({self._device.host})",
            manufacturer="Amazon",
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Send the power key (wakes the stick)."""
        await self._device.async_send_key("power")

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Send the sleep key."""
        await self._device.async_send_key("sleep")

    async def async_send_command(
        self, command: list[str], **kwargs: Any
    ) -> None:
        """Send commands; each is a key action name (see api.KEYCODES)."""
        repeats = kwargs.get("num_repeats", 1)
        for _ in range(repeats):
            for cmd in command:
                try:
                    await self._device.async_send_key(cmd)
                except InjectConnectionError as err:
                    self._attr_available = False
                    raise err

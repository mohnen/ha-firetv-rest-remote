"""Remote platform for Fire TV REST Remote."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.remote import RemoteEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FireTVRestRemoteConfigEntry
from .api import InjectConnectionError, InjectUncertainError
from .const import DOMAIN
from .device import FireTVDevice

SCAN_INTERVAL = timedelta(seconds=30)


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
    _attr_should_poll = True

    def __init__(self, entry: FireTVRestRemoteConfigEntry) -> None:
        """Initialise the entity."""
        self._device: FireTVDevice = entry.runtime_data
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Fire TV ({self._device.host})",
            manufacturer="Amazon",
        )

    async def async_update(self) -> None:
        """Poll the TV's wakefulness over adb."""
        state = await self._device.async_power_state()
        self._attr_available = state is not None
        if state is not None:
            self._attr_is_on = state

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Send the power key (wakes the stick)."""
        await self._device.async_send_key("power")
        self._attr_is_on = True

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Send the sleep key."""
        await self._device.async_send_key("sleep")
        self._attr_is_on = False

    async def async_send_command(
        self, command: list[str], **kwargs: Any
    ) -> None:
        """Send commands; each is a key action name (see api.KEYCODES)."""
        repeats = kwargs.get("num_repeats", 1)
        for _ in range(repeats):
            for cmd in command:
                try:
                    await self._device.async_send_key(cmd)
                except (
                    InjectConnectionError,
                    InjectUncertainError,
                ) as err:
                    self._attr_available = False
                    raise err

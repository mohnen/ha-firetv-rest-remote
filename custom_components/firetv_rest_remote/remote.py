"""Remote platform for Fire TV REST Remote."""

from __future__ import annotations

from typing import Any

from homeassistant.components.remote import RemoteEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FireTVRestRemoteConfigEntry
from .api import FireTVClient, FireTVConnectionError
from .const import DOMAIN, KEY_ACTIONS


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FireTVRestRemoteConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the remote entity."""
    async_add_entities([FireTVRemoteEntity(entry)])


class FireTVRemoteEntity(RemoteEntity):
    """A remote that sends keys to a Fire TV over its remote-app API."""

    _attr_has_entity_name = True
    _attr_name = "Remote"
    _attr_should_poll = False

    def __init__(self, entry: FireTVRestRemoteConfigEntry) -> None:
        """Initialise the entity."""
        self._client: FireTVClient = entry.runtime_data
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Fire TV ({self._client.host})",
            manufacturer="Amazon",
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Wake the Fire TV via its DIAL service."""
        await self._client.async_wake()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Send the sleep key."""
        await self._client.async_send_key("sleep")

    async def async_send_command(
        self, command: list[str], **kwargs: Any
    ) -> None:
        """Send commands.

        Each command is either a key action (see const.KEY_ACTIONS), a media
        action ("media:play", "media:scan_forward", "media:scan_backward"),
        "text:<string>" to type into the focused field, or "app:<package>"
        to launch an app.
        """
        repeats = kwargs.get("num_repeats", 1)
        for _ in range(repeats):
            for cmd in command:
                await self._send_one(cmd)

    async def _send_one(self, cmd: str) -> None:
        try:
            if cmd in KEY_ACTIONS:
                await self._client.async_send_key(cmd)
            elif cmd == "media:play":
                await self._client.async_send_media("play")
            elif cmd in ("media:scan_forward", "media:scan_backward"):
                direction = "forward" if cmd.endswith("forward") else "backward"
                await self._client.async_send_media(
                    "scan",
                    {
                        "direction": direction,
                        "durationInSeconds": "10",
                        "speed": "1",
                    },
                )
            elif cmd.startswith("text:"):
                await self._client.async_send_text(cmd[5:])
            elif cmd.startswith("app:"):
                await self._client.async_launch_app(cmd[4:])
            else:
                raise FireTVConnectionError(f"Unknown command: {cmd}")
        except FireTVConnectionError as err:
            self._attr_available = False
            raise err

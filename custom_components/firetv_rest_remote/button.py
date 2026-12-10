"""Button platform: one entity per remote key."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FireTVRestRemoteConfigEntry
from .api import KEYCODES, InjectConnectionError
from .const import DOMAIN
from .device import FireTVDevice

_FRIENDLY = {
    "dpad_up": "Direction Up",
    "dpad_down": "Direction Down",
    "dpad_left": "Direction Left",
    "dpad_right": "Direction Right",
    "select": "Select",
    "back": "Back",
    "home": "Home",
    "menu": "Menu",
    "settings": "Settings",
    "power": "Power",
    "sleep": "Sleep",
    "volume_up": "Volume Up",
    "volume_down": "Volume Down",
    "mute": "Mute",
    "play_pause": "Play",
    "stop": "Stop",
    "next": "Skip Forward",
    "previous": "Skip Back",
    "rewind": "Rewind",
    "fast_forward": "Fast Forward",
    "channel_up": "Channel Up",
    "channel_down": "Channel Down",
    "search": "Search",
    "pairing": "Pair Remote",
    "input": "Input Menu",
    "hdmi_1": "HDMI 1",
    "hdmi_2": "HDMI 2",
    "hdmi_3": "HDMI 3",
    "hdmi_4": "HDMI 4",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FireTVRestRemoteConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one button entity per key action."""
    device = entry.runtime_data
    async_add_entities(
        FireTVKeyButton(entry, device, action) for action in KEYCODES
    )


class FireTVKeyButton(ButtonEntity):
    """A button that injects one Android keycode on the Fire TV."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self,
        entry: FireTVRestRemoteConfigEntry,
        device: FireTVDevice,
        action: str,
    ) -> None:
        """Initialise the button."""
        self._device = device
        self._action = action
        self._attr_unique_id = f"{entry.entry_id}_{action}"
        self._attr_name = _FRIENDLY.get(action, action)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
        )

    async def async_press(self) -> None:
        """Inject the key."""
        try:
            await self._device.async_send_key(self._action)
        except InjectConnectionError:
            self._attr_available = False
            raise

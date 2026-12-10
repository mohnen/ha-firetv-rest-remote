"""The Fire TV REST Remote integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant

from .device import FireTVDevice

PLATFORMS: list[Platform] = [Platform.REMOTE, Platform.BUTTON]

type FireTVRestRemoteConfigEntry = ConfigEntry[FireTVDevice]


async def async_setup_entry(
    hass: HomeAssistant, entry: FireTVRestRemoteConfigEntry
) -> bool:
    """Set up Fire TV REST Remote from a config entry."""
    entry.runtime_data = FireTVDevice(hass, entry.data[CONF_HOST])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: FireTVRestRemoteConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

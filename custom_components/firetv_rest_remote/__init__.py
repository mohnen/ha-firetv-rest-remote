"""The Fire TV REST Remote integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import FireTVClient

PLATFORMS: list[Platform] = [Platform.REMOTE]

type FireTVRestRemoteConfigEntry = ConfigEntry[FireTVClient]


async def async_setup_entry(
    hass: HomeAssistant, entry: FireTVRestRemoteConfigEntry
) -> bool:
    """Set up Fire TV REST Remote from a config entry."""
    entry.runtime_data = FireTVClient(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_TOKEN],
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: FireTVRestRemoteConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

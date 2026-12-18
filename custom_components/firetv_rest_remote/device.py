"""Device supervisor: inject TCP client plus adb watchdog."""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant

from .api import (
    DEFAULT_PORT,
    InjectClient,
    InjectConnectionError,
    InjectUncertainError,
)
from .daemon import AdbDaemon

_LOGGER = logging.getLogger(__name__)


class FireTVDevice:
    """Sends keys via the inject daemon, reviving it over adb if needed."""

    def __init__(self, hass: HomeAssistant, host: str) -> None:
        """Initialise the device."""
        self.host = host
        self.client = InjectClient(host, DEFAULT_PORT)
        self.daemon = AdbDaemon(hass, host, DEFAULT_PORT)

    async def async_check(self) -> bool:
        """True when the daemon answers (after one adb revive attempt)."""
        if await self.client.async_check():
            return True
        if await self.daemon.async_ensure_daemon():
            return await self.client.async_check()
        return False

    async def async_power_state(self) -> bool | None:
        """True awake / False standby / None unreachable, via the daemon."""
        state = await self.client.async_power_state()
        if state is None and await self.daemon.async_ensure_daemon():
            state = await self.client.async_power_state()
        return state

    async def async_send_key(self, action: str) -> None:
        """Send a key action, relaunching the daemon once on failure."""
        try:
            await self.client.async_send_key(action)
        except InjectUncertainError:
            _LOGGER.warning(
                "Key '%s' may have reached the daemon; not resending",
                action,
            )
            raise
        except InjectConnectionError:
            if not await self.daemon.async_ensure_daemon():
                raise
            await self.client.async_send_key(action)

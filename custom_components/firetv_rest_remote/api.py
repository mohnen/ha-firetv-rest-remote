"""Client for the on-device inject daemon (device/inject.jar).

The daemon listens on TCP :16999 and speaks a line protocol:
KEY/DOWN/UP <android keycode> -> "ok"/"err". It injects keys via
InputManager.injectInputEvent as the shell user, so it needs the daemon
running on the stick (see device/install.ps1).
"""

from __future__ import annotations

import asyncio

# android.view.KeyEvent key codes
KEYCODES = {
    "dpad_up": 19,
    "dpad_down": 20,
    "dpad_left": 21,
    "dpad_right": 22,
    "select": 23,
    "back": 4,
    "home": 3,
    "menu": 82,
    "settings": 176,
    "power": 26,
    "sleep": 223,
    "volume_up": 24,
    "volume_down": 25,
    "mute": 164,
    "play_pause": 85,
    "stop": 86,
    "next": 87,
    "previous": 88,
    "rewind": 89,
    "fast_forward": 90,
    "channel_up": 166,
    "channel_down": 167,
    "search": 84,
    "pairing": 165,
    "input": 178,
    "hdmi_1": 243,
    "hdmi_2": 244,
    "hdmi_3": 245,
    "hdmi_4": 246,
}

DEFAULT_PORT = 16999


class InjectConnectionError(Exception):
    """The inject daemon could not be reached or rejected the command."""


class InjectUncertainError(Exception):
    """The command may have reached the daemon but the reply was lost.

    Never resent: a resend could execute the key a second time.
    """


class InjectClient:
    """Persistent TCP client for the inject daemon."""

    def __init__(self, host: str, port: int = DEFAULT_PORT) -> None:
        """Initialise the client."""
        self.host = host
        self.port = port
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._lock = asyncio.Lock()

    async def _send(self, line: str) -> str | None:
        """Send one command line, reconnecting once on failure."""
        async with self._lock:
            for attempt in range(2):
                try:
                    if self._writer is None or self._writer.is_closing():
                        self._reader, self._writer = await asyncio.wait_for(
                            asyncio.open_connection(self.host, self.port), 10
                        )
                    self._writer.write(line.encode() + b"\n")
                    await self._writer.drain()
                except (TimeoutError, OSError) as err:
                    self._reader = None
                    self._writer = None
                    if attempt:
                        raise InjectConnectionError(
                            f"Cannot reach {self.host}:{self.port}: {err}"
                        ) from err
                    continue
                try:
                    resp = await asyncio.wait_for(self._reader.readline(), 10)
                except (TimeoutError, OSError) as err:
                    self._reader = None
                    self._writer = None
                    raise InjectUncertainError(
                        f"Reply lost from {self.host}:{self.port}: {err}"
                    ) from err
                return resp.strip().decode()
        return None

    async def async_send_key(self, action: str) -> None:
        """Send a named key action (see KEYCODES)."""
        code = KEYCODES.get(action)
        if code is None:
            raise InjectConnectionError(f"Unknown action: {action}")
        if await self._send(f"KEY {code}") != "ok":
            raise InjectConnectionError(f"Daemon rejected KEY {code}")

    async def async_power_state(self) -> bool | None:
        """True awake / False standby, via the daemon's STATE command."""
        try:
            resp = await self._send("STATE")
        except (InjectConnectionError, InjectUncertainError):
            return None
        if resp == "awake":
            return True
        if resp == "asleep":
            return False
        return None

    async def async_check(self) -> bool:
        """Return True when the daemon is reachable."""
        try:
            async with self._lock:
                self._reader, self._writer = await asyncio.wait_for(
                    asyncio.open_connection(self.host, self.port), 5
                )
            return True
        except (TimeoutError, OSError):
            self._reader = None
            self._writer = None
            return False

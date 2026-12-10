"""Client for the Fire TV remote-app HTTPS API on port 8080."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import API_KEY, DIAL_PORT, FIRETV_PORT


class FireTVConnectionError(Exception):
    """The Fire TV could not be reached."""


class FireTVAuthError(Exception):
    """PIN was rejected or the client token is invalid/missing."""


class FireTVClient:
    """Wrap the undocumented Fire TV remote-app REST API.

    Pairing flow: ``async_pin_display`` makes the TV show a 4-digit PIN,
    ``async_pin_verify`` exchanges it for the client token used on every
    subsequent request.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        token: str | None = None,
    ) -> None:
        """Initialise the client."""
        self._session = session
        self.host = host
        self.token = token
        self._base = f"https://{host}:{FIRETV_PORT}"

    def _headers(self) -> dict[str, str]:
        headers = {
            "X-Api-Key": API_KEY,
            "User-Agent": "okhttp/4.10.0",
            "Content-Type": "application/json; charset=utf-8",
        }
        if self.token:
            headers["X-Client-Token"] = self.token
        return headers

    async def _request(
        self,
        method: str,
        url: str,
        *,
        json: dict[str, Any] | None = None,
    ) -> Any:
        try:
            async with asyncio.timeout(10):
                resp = await self._session.request(
                    method,
                    url,
                    headers=self._headers(),
                    json=json,
                    ssl=False,
                )
        except (aiohttp.ClientError, TimeoutError) as err:
            raise FireTVConnectionError(f"Cannot reach {url}: {err}") from err
        if resp.status in (401, 403):
            raise FireTVAuthError(f"{url} rejected the client token")
        if resp.status >= 400:
            raise FireTVConnectionError(f"{url} returned HTTP {resp.status}")
        text = await resp.text()
        if not text:
            return None
        return await resp.json()

    async def async_wake(self) -> None:
        """Wake the device / activate the remote service via DIAL."""
        await self._request(
            "POST", f"http://{self.host}:{DIAL_PORT}/apps/FireTVRemote"
        )

    async def async_pin_display(self, friendly_name: str) -> None:
        """Ask the TV to display a 4-digit pairing PIN."""
        await self._request(
            "POST",
            f"{self._base}/v1/FireTV/pin/display",
            json={"friendlyName": friendly_name},
        )

    async def async_pin_verify(self, pin: str) -> str:
        """Exchange the displayed PIN for a client token."""
        result = await self._request(
            "POST", f"{self._base}/v1/FireTV/pin/verify", json={"pin": pin}
        )
        token = (result or {}).get("description") or ""
        if not token:
            raise FireTVAuthError("PIN was rejected")
        self.token = token
        return token

    async def async_send_key(self, action: str) -> None:
        """Send a remote key: dpad_up/down/left/right, select, back, home,
        menu, sleep, power."""
        await self._request("POST", f"{self._base}/v1/FireTV?action={action}")

    async def async_send_media(
        self, action: str, body: dict[str, Any] | None = None
    ) -> None:
        """Send a media command: play (toggle) or scan."""
        await self._request(
            "POST", f"{self._base}/v1/media?action={action}", json=body
        )

    async def async_send_text(self, text: str) -> None:
        """Type a string into the focused input field."""
        await self._request(
            "POST", f"{self._base}/v1/FireTV/keyboard", json={"text": text}
        )

    async def async_launch_app(self, package: str) -> None:
        """Launch an installed app by package name."""
        await self._request(
            "POST",
            f"{self._base}/v1/FireTV/app/",
            json={"packageName": package},
        )

    async def async_status(self) -> dict[str, Any]:
        """Return device status; doubles as a token validity check."""
        result = await self._request("GET", f"{self._base}/v1/FireTV/status")
        return result or {}

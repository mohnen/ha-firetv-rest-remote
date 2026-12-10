"""Config flow for the Fire TV REST Remote integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_TOKEN
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import FireTVAuthError, FireTVClient, FireTVConnectionError
from .const import CONF_FRIENDLY_NAME, CONF_PIN, DEFAULT_FRIENDLY_NAME, DOMAIN


class FireTVRestRemoteConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Fire TV REST Remote."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialise the flow."""
        self._client: FireTVClient | None = None
        self._host: str = ""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the Fire TV host and trigger PIN display."""
        errors: dict[str, str] = {}
        if user_input is not None:
            self._host = user_input[CONF_HOST].strip()
            self._client = FireTVClient(
                async_get_clientsession(self.hass), self._host
            )
            try:
                await self._client.async_wake()
                await self._client.async_pin_display(
                    user_input.get(CONF_FRIENDLY_NAME) or DEFAULT_FRIENDLY_NAME
                )
            except FireTVConnectionError:
                errors["base"] = "cannot_connect"
            except FireTVAuthError:
                errors["base"] = "invalid_auth"
            else:
                return await self.async_step_pin()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST): str,
                    vol.Optional(
                        CONF_FRIENDLY_NAME, default=DEFAULT_FRIENDLY_NAME
                    ): str,
                }
            ),
            errors=errors,
        )

    async def async_step_pin(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Verify the PIN shown on the TV and store the token."""
        errors: dict[str, str] = {}
        assert self._client is not None
        if user_input is not None:
            try:
                token = await self._client.async_pin_verify(
                    user_input[CONF_PIN].strip()
                )
            except FireTVAuthError:
                errors["base"] = "invalid_auth"
            except FireTVConnectionError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(self._host)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Fire TV ({self._host})",
                    data={CONF_HOST: self._host, CONF_TOKEN: token},
                )

        return self.async_show_form(
            step_id="pin",
            data_schema=vol.Schema({vol.Required(CONF_PIN): str}),
            errors=errors,
        )

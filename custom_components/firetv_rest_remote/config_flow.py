"""Config flow for the Fire TV REST Remote integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST

from .const import DOMAIN
from .device import FireTVDevice


class FireTVRestRemoteConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Fire TV REST Remote."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the Fire TV host and probe/revive the inject daemon."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            device = FireTVDevice(self.hass, host)
            if await device.async_check():
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Fire TV ({host})",
                    data={CONF_HOST: host},
                )
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
            errors=errors,
        )

    async def async_step_dhcp(
        self, discovery_info: DhcpServiceInfo
    ) -> ConfigFlowResult:
        """Handle a DHCP discovery of an Amazon-OUI device."""
        host = discovery_info.ip
        device = FireTVDevice(self.hass, host)
        if not await device.async_check():
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(discovery_info.macaddress)
        self._abort_if_unique_id_configured()
        self._async_abort_entries_match({CONF_HOST: host})
        self._discovered_host = host
        self.context["title_placeholders"] = {"name": f"Fire TV ({host})"}
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm adding the discovered Fire TV."""
        if user_input is not None:
            return self.async_create_entry(
                title=f"Fire TV ({self._discovered_host})",
                data={CONF_HOST: self._discovered_host},
            )
        return self.async_show_form(
            step_id="discovery_confirm",
            description_placeholders={"host": self._discovered_host},
        )

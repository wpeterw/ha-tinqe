"""Config flow for Tinqe."""
from __future__ import annotations

from typing import Any, cast

import voluptuous as vol
from aiohttp import ClientSession

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TinqeApi, TinqeApiError, TinqeAuthError
from .const import DOMAIN


class TinqeConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Tinqe."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None):
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            session: ClientSession = async_get_clientsession(self.hass)
            api = TinqeApi(session)
            try:
                await api.async_login(
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                )
            except TinqeAuthError:
                errors["base"] = "invalid_auth"
            except TinqeApiError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_USERNAME],
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=cast(
                Any,
                vol.Schema(
                    {
                        vol.Required(CONF_USERNAME): str,
                        vol.Required(CONF_PASSWORD): str,
                    }
                ),
            ),
            errors=errors,
        )

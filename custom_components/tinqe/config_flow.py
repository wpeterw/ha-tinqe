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
            error = await self._async_validate_credentials(
                user_input[CONF_USERNAME],
                user_input[CONF_PASSWORD],
            )
            if error is None:
                await self.async_set_unique_id(user_input[CONF_USERNAME].lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_USERNAME],
                    data=user_input,
                )
            errors["base"] = error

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

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> config_entries.ConfigFlowResult:
        """Handle reauthentication for an existing entry."""
        self._reauth_entry = self.hass.config_entries.async_get_entry(
            self.context["entry_id"]
        )
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Confirm updated credentials for an existing entry."""
        errors: dict[str, str] = {}
        entry = self._reauth_entry
        if entry is None:
            return self.async_abort(reason="unknown")

        if user_input is not None:
            error = await self._async_validate_credentials(
                entry.data[CONF_USERNAME],
                user_input[CONF_PASSWORD],
            )
            if error is None:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]},
                )
            errors["base"] = error

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=cast(
                Any,
                vol.Schema({vol.Required(CONF_PASSWORD): str}),
            ),
            errors=errors,
        )

    async def _async_validate_credentials(
        self, username: str, password: str
    ) -> str | None:
        """Validate credentials and return a flow error key when invalid."""
        session: ClientSession = async_get_clientsession(self.hass)
        api = TinqeApi(session)
        try:
            await api.async_login(username, password)
        except TinqeAuthError:
            return "invalid_auth"
        except TinqeApiError:
            return "cannot_connect"
        return None

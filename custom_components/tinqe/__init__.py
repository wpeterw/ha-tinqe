"""The Tinqe integration."""
from __future__ import annotations

from aiohttp import ClientSession

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TinqeApi, TinqeApiError
from .const import DOMAIN

type TinqeConfigEntry = ConfigEntry[TinqeApi]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the Tinqe integration."""
    hass.data.setdefault(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: TinqeConfigEntry) -> bool:
    """Set up Tinqe from a config entry."""
    session: ClientSession = async_get_clientsession(hass)
    api = TinqeApi(session)
    try:
        await api.async_login(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
    except TinqeApiError as err:
        raise ConfigEntryNotReady from err

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = api
    # Sensor entities will be forwarded after the service API contracts
    # and response schemas have been confirmed from the decompiled sources.
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TinqeConfigEntry) -> bool:
    """Unload Tinqe from a config entry."""
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return True

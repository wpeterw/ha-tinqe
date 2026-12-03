"""The Tinqe integration."""
from __future__ import annotations

from aiohttp import ClientSession

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TinqeApi, TinqeApiError
from .const import DOMAIN, PLATFORMS
from .coordinator import TinqeDataUpdateCoordinator

type TinqeConfigEntry = ConfigEntry[TinqeDataUpdateCoordinator]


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

    coordinator = TinqeDataUpdateCoordinator(hass, api)
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception as err:
        raise ConfigEntryNotReady from err

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TinqeConfigEntry) -> bool:
    """Unload Tinqe from a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok

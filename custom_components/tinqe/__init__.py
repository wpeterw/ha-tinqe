"""The Tinqe integration."""
from __future__ import annotations

from aiohttp import ClientSession

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TinqeApi, TinqeApiError, TinqeAuthError
from .const import PLATFORMS
from .coordinator import TinqeDataUpdateCoordinator

type TinqeConfigEntry = ConfigEntry[TinqeDataUpdateCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: TinqeConfigEntry) -> bool:
    """Set up Tinqe from a config entry."""
    session: ClientSession = async_get_clientsession(hass)
    api = TinqeApi(session)
    try:
        await api.async_login(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
    except TinqeAuthError as err:
        raise ConfigEntryAuthFailed("Invalid Tinqe credentials") from err
    except TinqeApiError as err:
        raise ConfigEntryNotReady("Unable to authenticate with Tinqe") from err

    coordinator = TinqeDataUpdateCoordinator(hass, api)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TinqeConfigEntry) -> bool:
    """Unload Tinqe platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

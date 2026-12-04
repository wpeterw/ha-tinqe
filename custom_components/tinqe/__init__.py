"""The Tinqe integration."""

from __future__ import annotations

from uuid import uuid4

from aiohttp import ClientSession
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .api import TinqeApi, TinqeApiError
from .const import PLATFORMS
from .coordinator import TinqeDataUpdateCoordinator

type TinqeConfigEntry = ConfigEntry[TinqeDataUpdateCoordinator]

STORAGE_VERSION = 1
STORAGE_KEY = "tinqe_device_id"


async def async_setup_entry(hass: HomeAssistant, entry: TinqeConfigEntry) -> bool:
    """Set up Tinqe from a config entry."""
    session: ClientSession = async_get_clientsession(hass)
    device_id = await async_get_device_id(hass)
    api = TinqeApi(session, device_id=device_id)
    
    try:
        await api.async_login(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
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


async def async_get_device_id(hass: HomeAssistant) -> str:
    """Get or create a persistent Tinqe device ID."""
    store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
    data = await store.async_load()

    if data and isinstance(data.get("device_id"), str):
        return data["device_id"]

    device_id = str(uuid4())
    await store.async_save({"device_id": device_id})

    return device_id

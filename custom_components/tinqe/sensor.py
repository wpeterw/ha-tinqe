"""Sensor platform for Tinqe."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Set up Tinqe sensors."""
    # Sensors will be registered when the API response schemas are confirmed.
    return

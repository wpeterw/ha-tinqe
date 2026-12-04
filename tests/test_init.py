"""Tests for Tinqe config-entry setup and unloading."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from custom_components.tinqe.api import TinqeApiError, TinqeAuthError
from custom_components.tinqe.const import DOMAIN


def _config_entry() -> MockConfigEntry:
    """Create a Tinqe config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="person@example.com",
        unique_id="person@example.com",
        data={CONF_USERNAME: "person@example.com", CONF_PASSWORD: "secret"},
    )


async def test_setup_and_unload(hass: HomeAssistant) -> None:
    """A valid account sets up and unloads cleanly."""
    entry = _config_entry()
    entry.add_to_hass(hass)

    with (
        patch("custom_components.tinqe.TinqeApi.async_login", new_callable=AsyncMock),
        patch(
            "custom_components.tinqe.TinqeApi.async_get_energy",
            new_callable=AsyncMock,
            return_value={"super_contracts": []},
        ),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert entry.state is ConfigEntryState.LOADED
        assert entry.runtime_data is not None

        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retries_when_api_is_unavailable(hass: HomeAssistant) -> None:
    """A temporary API failure schedules a setup retry."""
    entry = _config_entry()
    entry.add_to_hass(hass)

    with (
        patch("custom_components.tinqe.TinqeApi.async_login", new_callable=AsyncMock),
        patch(
            "custom_components.tinqe.TinqeApi.async_get_energy",
            new_callable=AsyncMock,
            side_effect=TinqeApiError("service unavailable"),
        ),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_requires_reauthentication_for_invalid_credentials(
    hass: HomeAssistant,
) -> None:
    """Invalid credentials do not schedule transient setup retries."""
    entry = _config_entry()
    entry.add_to_hass(hass)

    with patch(
        "custom_components.tinqe.TinqeApi.async_login",
        new_callable=AsyncMock,
        side_effect=TinqeAuthError("invalid credentials"),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_ERROR

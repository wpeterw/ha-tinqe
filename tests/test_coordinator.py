"""Tests for the Tinqe data coordinator."""
from __future__ import annotations

from unittest.mock import AsyncMock
from unittest.mock import AsyncMock, MagicMock

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.tinqe.api import TinqeApiError
from custom_components.tinqe.coordinator import TinqeDataUpdateCoordinator


@pytest.fixture
def api():
    """Return a mocked Tinqe API client."""
    from unittest.mock import MagicMock

    client = MagicMock()
    client.async_get_energy = AsyncMock()
    client.async_get_electricity_last_known_day = AsyncMock()
    client.async_get_gas_last_known_day = AsyncMock()
    return client


async def test_coordinator_fetches_both_meters(
    hass: HomeAssistant, api
) -> None:
    """The coordinator fetches electricity and gas independently."""
    api.async_get_energy.return_value = {
        "energy_available": True,
        "super_contracts": [
            {
                "electricity_contract": {"ean": "electricity-ean"},
                "gas_contract": {"ean": "gas-ean"},
            }
        ],
    }
    api.async_get_electricity_last_known_day.return_value = {
        "datetime": "2026-12-02T00:00:00",
        "usage_lv": 4.2,
        "usage_tlv": 1.1,
    }
    api.async_get_gas_last_known_day.return_value = {
        "datetime": "2026-12-02T00:00:00",
        "usage": 0.8,
    }
async def test_coordinator_fetches_both_meters(hass: HomeAssistant, api) -> None:
    """The coordinator fetches electricity and gas independently."""
    api.async_get_energy.return_value = {
        "energy_available": True,
        "super_contracts": [{
            "electricity_contract": {"ean": "electricity-ean"},
            "gas_contract": {"ean": "gas-ean"},
        }],
    }
    api.async_get_electricity_last_known_day.return_value = {"usage_lv": 4.2}
    api.async_get_gas_last_known_day.return_value = {"usage": 0.8}

    coordinator = TinqeDataUpdateCoordinator(hass, api)
    await coordinator.async_refresh()

    assert coordinator.data["electricity"]["usage_lv"] == 4.2
    assert coordinator.data["gas"]["usage"] == 0.8
    api.async_get_electricity_last_known_day.assert_awaited_once_with(
        "electricity-ean"
    )
    api.async_get_electricity_last_known_day.assert_awaited_once_with("electricity-ean")
    api.async_get_gas_last_known_day.assert_awaited_once_with("gas-ean")


@pytest.mark.parametrize(
    ("electricity", "gas", "expected_electricity", "expected_gas"),
    [
        ({"ean": "electricity-ean"}, None, "electricity-ean", None),
        (None, {"ean": "gas-ean"}, None, "gas-ean"),
    ],
)
async def test_coordinator_supports_single_meter(
    hass: HomeAssistant,
    api,
    electricity,
    gas,
    expected_electricity,
    expected_gas,
) -> None:
    """An account can have only one type of energy connection."""
    api.async_get_energy.return_value = {
        "super_contracts": [
            {
                "electricity_contract": electricity,
                "gas_contract": gas,
            }
        ]
    hass: HomeAssistant, api, electricity, gas, expected_electricity, expected_gas
) -> None:
    """An account can have only one type of energy connection."""
    api.async_get_energy.return_value = {
        "super_contracts": [{
            "electricity_contract": electricity,
            "gas_contract": gas,
        }],
    }
    if expected_electricity:
        api.async_get_electricity_last_known_day.return_value = {"usage_lv": 2.0}
    if expected_gas:
        api.async_get_gas_last_known_day.return_value = {"usage": 1.0}

    coordinator = TinqeDataUpdateCoordinator(hass, api)
    await coordinator.async_refresh()

    assert coordinator.data["electricity_ean"] == expected_electricity
    assert coordinator.data["gas_ean"] == expected_gas


async def test_coordinator_keeps_working_meter_when_other_fails(
    hass: HomeAssistant, api
) -> None:
    """A failure for one meter does not hide data from the other."""
    api.async_get_energy.return_value = {
        "super_contracts": [
            {
                "electricity_contract": {"ean": "electricity-ean"},
                "gas_contract": {"ean": "gas-ean"},
            }
        ]
        "super_contracts": [{
            "electricity_contract": {"ean": "electricity-ean"},
            "gas_contract": {"ean": "gas-ean"},
        }],
    }
    api.async_get_electricity_last_known_day.side_effect = TinqeApiError("offline")
    api.async_get_gas_last_known_day.return_value = {"usage": 1.0}

    coordinator = TinqeDataUpdateCoordinator(hass, api)
    await coordinator.async_refresh()

    assert coordinator.data["electricity"] is None
    assert coordinator.data["gas"]["usage"] == 1.0
    assert coordinator.data["electricity_error"] == "offline"


async def test_coordinator_fails_when_all_configured_meters_fail(
    hass: HomeAssistant, api
) -> None:
    """The coordinator reports a failed update if no meter can be read."""
    api.async_get_energy.return_value = {
        "super_contracts": [
            {
                "electricity_contract": {"ean": "electricity-ean"},
                "gas_contract": None,
            }
        ]
        "super_contracts": [{
            "electricity_contract": {"ean": "electricity-ean"},
            "gas_contract": None,
        }],
    }
    api.async_get_electricity_last_known_day.side_effect = TinqeApiError("offline")

    coordinator = TinqeDataUpdateCoordinator(hass, api)
    with pytest.raises(UpdateFailed):
        await coordinator._async_update_data()

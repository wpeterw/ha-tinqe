"""Data update coordinator for Tinqe."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import TinqeApi, TinqeApiError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def _ean(contract: Any) -> str | None:
    """Return a validated EAN from a contract object."""
    if not isinstance(contract, dict):
        return None
    value = contract.get("ean")
    return value if isinstance(value, str) and value else None


class TinqeDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch usage data and day-ahead electricity prices."""

    def __init__(self, hass: HomeAssistant, api: TinqeApi) -> None:
        """Initialize the coordinator."""
        self.api = api
        super().__init__(
            hass,
            logger=_LOGGER,
            name=DOMAIN,
            update_interval=timedelta(minutes=30),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch contracts, latest usage records, and electricity prices."""
        try:
            energy = await self.api.async_get_energy()
        except TinqeApiError as err:
            raise UpdateFailed("Unable to retrieve Tinqe energy contracts") from err

        if not isinstance(energy, dict):
            raise UpdateFailed("Tinqe returned an invalid energy profile")

        contracts = energy.get("super_contracts")
        contract = contracts[0] if isinstance(contracts, list) and contracts else {}
        if not isinstance(contract, dict):
            contract = {}

        electricity_ean = _ean(contract.get("electricity_contract"))
        gas_ean = _ean(contract.get("gas_contract"))
        result: dict[str, Any] = {
            "energy_available": energy.get("energy_available"),
            "contract": contract,
            "electricity_ean": electricity_ean,
            "gas_ean": gas_ean,
            "electricity": None,
            "gas": None,
            "electricity_prices": None,
            "electricity_error": None,
            "gas_error": None,
            "electricity_prices_error": None,
        }

        try:
            prices = await self.api.async_get_electricity_prices()
            if isinstance(prices, list):
                result["electricity_prices"] = prices
            else:
                _LOGGER.warning("Tinqe returned an invalid electricity price payload")
                result["electricity_prices_error"] = "Invalid price response"
        except TinqeApiError as err:
            _LOGGER.warning("Unable to retrieve Tinqe electricity prices: %s", err)
            result["electricity_prices_error"] = str(err)

        if electricity_ean:
            try:
                result["electricity"] = (
                    await self.api.async_get_electricity_last_known_day(
                        electricity_ean
                    )
                )
            except TinqeApiError as err:
                _LOGGER.warning("Unable to retrieve Tinqe electricity usage: %s", err)
                result["electricity_error"] = str(err)

        if gas_ean:
            try:
                result["gas"] = await self.api.async_get_gas_last_known_day(gas_ean)
            except TinqeApiError as err:
                _LOGGER.warning("Unable to retrieve Tinqe gas usage: %s", err)
                result["gas_error"] = str(err)

        configured_eans = [ean for ean in (electricity_ean, gas_ean) if ean]
        if configured_eans and all(
            result[key] is None
            for key, ean in (
                ("electricity", electricity_ean),
                ("gas", gas_ean),
            )
            if ean
        ) and result["electricity_prices"] is None:
            raise UpdateFailed("Unable to retrieve Tinqe electricity or gas data")

        return result

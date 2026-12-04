"""Data update coordinator for Tinqe."""
from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import TinqeApi, TinqeApiError
from .const import DOMAIN
from .models import (
    CoordinatorData,
    EnergyProfile,
    PricePoint,
    UsageRecord,
)

_LOGGER = logging.getLogger(__name__)


def _ean(contract: Any) -> str | None:
    """Return a validated EAN from a contract object."""
    if not isinstance(contract, dict):
        return None
    value = contract.get("ean")
    return value if isinstance(value, str) and value else None


class TinqeDataUpdateCoordinator(DataUpdateCoordinator[CoordinatorData]):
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

    async def _async_update_data(self) -> CoordinatorData:
        """Fetch contracts, latest usage records, and electricity prices."""
        energy = await self._async_get_energy()
        contract = energy.contract
        electricity_prices, electricity_prices_error = await self._async_fetch_prices()
        electricity = None
        electricity_error = None
        if contract.electricity_ean:
            electricity, electricity_error = (
                await self._async_fetch_usage(
                    contract.electricity_ean,
                    self.api.async_get_electricity_last_known_day,
                    "electricity",
                )
            )
        gas = None
        gas_error = None
        if contract.gas_ean:
            gas, gas_error = await self._async_fetch_usage(
                contract.gas_ean,
                self.api.async_get_gas_last_known_day,
                "gas",
            )

        result = CoordinatorData(
            energy_available=energy.energy_available,
            contract=contract,
            electricity=electricity,
            gas=gas,
            electricity_prices=electricity_prices,
            electricity_error=electricity_error,
            gas_error=gas_error,
            electricity_prices_error=electricity_prices_error,
        )
        if (
            (contract.electricity_ean or contract.gas_ean)
            and electricity is None
            and gas is None
            and electricity_prices is None
        ):
            raise UpdateFailed("Unable to retrieve Tinqe electricity or gas data")

        return result

    async def _async_get_energy(self) -> EnergyProfile:
        """Fetch and validate the energy profile."""
        try:
            energy = await self.api.async_get_energy()
        except TinqeApiError as err:
            raise UpdateFailed("Unable to retrieve Tinqe energy contracts") from err
        if not isinstance(energy, dict):
            raise UpdateFailed("Tinqe returned an invalid energy profile")
        return EnergyProfile.from_payload(energy)

    async def _async_fetch_prices(
        self,
    ) -> tuple[tuple[PricePoint, ...] | None, str | None]:
        """Fetch and validate electricity prices."""
        try:
            prices = await self.api.async_get_electricity_prices()
        except TinqeApiError as err:
            _LOGGER.warning("Unable to retrieve Tinqe electricity prices: %s", err)
            return None, str(err)
        if not isinstance(prices, list):
            _LOGGER.warning("Tinqe returned an invalid electricity price payload")
            return None, "Invalid price response"
        return (
            tuple(
                price
                for item in prices
                if (price := PricePoint.from_payload(item)) is not None
            ),
            None,
        )

    async def _async_fetch_usage(
        self,
        ean: str,
        fetch_usage: Callable[[str], Awaitable[Any]],
        contract_type: str,
    ) -> tuple[UsageRecord | None, str | None]:
        """Fetch and validate a last-known-day usage record."""
        try:
            usage = await fetch_usage(ean)
        except TinqeApiError as err:
            _LOGGER.warning("Unable to retrieve Tinqe %s usage: %s", contract_type, err)
            return None, str(err)
        if not isinstance(usage, dict):
            _LOGGER.warning("Tinqe returned an invalid %s usage payload", contract_type)
            return None, "Invalid usage response"
        return UsageRecord.from_payload(usage), None

"""Sensors for Tinqe electricity and gas usage and electricity prices."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import TinqeDataUpdateCoordinator
from .entity import TinqeEntity


def _number(value: Any) -> float | None:
    """Convert an API number to a sensor value."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


class TinqeUsageSensor(TinqeEntity, SensorEntity):
    """Represent one latest-known-day usage value."""

    _attr_state_class = SensorStateClass.TOTAL

    def __init__(
        self,
        coordinator: TinqeDataUpdateCoordinator,
        *,
        key: str,
        name: str,
        device_class: SensorDeviceClass,
        native_unit: str,
        field: str,
        contract_type: str,
    ) -> None:
        """Initialize the usage sensor."""
        super().__init__(coordinator)
        self._field = field
        self._contract_type = contract_type
        self._attr_name = name
        self._attr_unique_id = f"{DOMAIN}_{key}"
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = native_unit

    @property
    def _record(self) -> dict[str, Any] | None:
        """Return the latest usage record."""
        record = self.coordinator.data.get(self._contract_type)
        return record if isinstance(record, dict) else None

    @property
    def last_reset(self) -> datetime | None:  # ty: ignore[incompatible-property-override]
        """Return midnight at the start of the reported usage day."""
        record = self._record
        raw_datetime = record.get("datetime") if record else None
        if not isinstance(raw_datetime, str):
            return None
        try:
            measured_at = datetime.fromisoformat(raw_datetime)
        except ValueError:
            return None
        if measured_at.tzinfo is None:
            measured_at = measured_at.replace(
                tzinfo=dt_util.get_time_zone(self.hass.config.time_zone)
            )
        return measured_at.replace(hour=0, minute=0, second=0, microsecond=0)

    @property
    def native_value(self) -> float | None:  # ty: ignore[incompatible-property-override]
        """Return the usage value."""
        if self._record is None:
            return None
        return _number(self._record.get(self._field))

    @property
    def extra_state_attributes(  # ty: ignore[incompatible-property-override]
        self,
    ) -> dict[str, Any]:
        """Expose the measurement date and related API values."""
        record = self._record
        if record is None:
            return {}

        attributes: dict[str, Any] = {}
        if record.get("datetime") is not None:
            attributes["datetime"] = record["datetime"]

        if self._contract_type == "electricity":
            attributes["usage_lv_kwh"] = record.get("usage_lv")
            attributes["usage_tlv_kwh"] = record.get("usage_tlv")
            attributes["costs_lv"] = record.get("costs_lv")
            attributes["costs_tlv"] = record.get("costs_tlv")
            children = record.get("children")
            if isinstance(children, list):
                attributes["peak_offpeak"] = [
                    {
                        "is_peak": child.get("is_peak"),
                        "usage_lv_kwh": child.get("usage_lv"),
                        "usage_tlv_kwh": child.get("usage_tlv"),
                    }
                    for child in children
                    if isinstance(child, dict)
                ]
        else:
            attributes["costs"] = record.get("costs")

        return attributes


class TinqeElectricityPriceSensor(TinqeEntity, SensorEntity):
    """Expose the current day-ahead electricity price in EUR per kWh."""

    _attr_native_unit_of_measurement = "€/kWh"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 5

    def __init__(self, coordinator: TinqeDataUpdateCoordinator) -> None:
        """Initialize the price sensor."""
        super().__init__(coordinator)
        self._attr_name = "Electricity price"
        self._attr_unique_id = f"{DOMAIN}_electricity_price"

    @property
    def _prices(self) -> list[dict[str, Any]]:
        """Return valid price records from the API."""
        prices = self.coordinator.data.get("electricity_prices")
        return [item for item in prices if isinstance(item, dict)] if isinstance(
            prices, list
        ) else []

    def _parsed_prices(self) -> list[tuple[datetime, float]]:
        """Parse timestamps and convert API prices to EUR/kWh.

        The Android app divides the API's price field by ten before displaying
        it as EUR/kWh.
        """
        parsed: list[tuple[datetime, float]] = []
        for item in self._prices:
            timestamp = item.get("datetime")
            price = _number(item.get("price"))
            if not isinstance(timestamp, str) or price is None:
                continue
            try:
                measured_at = datetime.fromisoformat(timestamp)
            except ValueError:
                continue
            if measured_at.tzinfo is None:
                measured_at = measured_at.replace(
                    tzinfo=dt_util.get_time_zone(self.hass.config.time_zone)
                )
            parsed.append((measured_at, price / 10))
        return sorted(parsed, key=lambda item: item[0])

    @property
    def native_value(self) -> float | None:  # ty: ignore[incompatible-property-override]
        """Return the latest price whose timestamp is not in the future."""
        now = dt_util.now()
        current = [price for timestamp, price in self._parsed_prices() if timestamp <= now]
        return current[-1] if current else None

    @property
    def extra_state_attributes(  # ty: ignore[incompatible-property-override]
        self,
    ) -> dict[str, Any]:
        """Expose the available day-ahead price curve."""
        prices = self._parsed_prices()
        if not prices:
            return {}
        now = dt_util.now()
        current = next(
            (timestamp.isoformat() for timestamp, _ in reversed(prices) if timestamp <= now),
            None,
        )
        return {
            "current_period": current,
            "prices": [
                {"datetime": timestamp.isoformat(), "price_eur_per_kwh": price}
                for timestamp, price in prices
            ],
        }


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Set up Tinqe sensors."""
    coordinator: TinqeDataUpdateCoordinator = entry.runtime_data
    entities: list[SensorEntity] = []

    if coordinator.data.get("electricity_ean"):
        entities.extend(
            [
                TinqeUsageSensor(
                    coordinator,
                    key="electricity_consumption",
                    name="Electricity consumption",
                    device_class=SensorDeviceClass.ENERGY,
                    native_unit=UnitOfEnergy.KILO_WATT_HOUR,
                    field="usage_lv",
                    contract_type="electricity",
                ),
                TinqeUsageSensor(
                    coordinator,
                    key="electricity_return",
                    name="Electricity feed-in",
                    device_class=SensorDeviceClass.ENERGY,
                    native_unit=UnitOfEnergy.KILO_WATT_HOUR,
                    field="usage_tlv",
                    contract_type="electricity",
                ),
            ]
        )

    if coordinator.data.get("gas_ean"):
        entities.append(
            TinqeUsageSensor(
                coordinator,
                key="gas_consumption",
                name="Gas consumption",
                device_class=SensorDeviceClass.GAS,
                native_unit=UnitOfVolume.CUBIC_METERS,
                field="usage",
                contract_type="gas",
            )
        )

    if coordinator.data.get("electricity_prices") is not None:
        entities.append(TinqeElectricityPriceSensor(coordinator))

    async_add_entities(entities)

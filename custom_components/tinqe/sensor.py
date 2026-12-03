"""Sensors for Tinqe electricity and gas usage."""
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
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import TinqeDataUpdateCoordinator


def _number(value: Any) -> float | None:
    """Convert an API number to a sensor value."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


class TinqeUsageSensor(CoordinatorEntity[TinqeDataUpdateCoordinator], SensorEntity):
    """Represent one latest-known-day usage value."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.TOTAL
    _attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, "account")},
        name="Tinqe",
        manufacturer="Enviem",
        model="Energy monitoring",
    )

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
    def last_reset(self) -> datetime | None:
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
    def native_value(self) -> float | None:
        """Return the usage value."""
        if self._record is None:
            return None
        return _number(self._record.get(self._field))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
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


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Set up Tinqe usage sensors."""
    coordinator: TinqeDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[TinqeUsageSensor] = []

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

    async_add_entities(entities)

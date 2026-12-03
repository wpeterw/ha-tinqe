"""Tests for Tinqe usage sensors."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant
from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.tinqe.coordinator import TinqeDataUpdateCoordinator
from custom_components.tinqe.sensor import TinqeUsageSensor


async def test_electricity_sensor_value_and_attributes(hass: HomeAssistant) -> None:
    """Electricity sensor exposes import, export, and tariff breakdown."""
    coordinator = TinqeDataUpdateCoordinator(hass, None)
    coordinator.data = {
        "electricity": {
            "datetime": "2026-12-02T00:00:00",
            "usage_lv": 5.25,
            "usage_tlv": 2.5,
            "costs_lv": 1.2,
            "costs_tlv": 0.3,
            "children": [{"is_peak": True, "usage_lv": 3.0, "usage_tlv": 1.0}],
        }
    }
    sensor = TinqeUsageSensor(
        coordinator,
        key="electricity_consumption",
        name="Electricity consumption",
        device_class=SensorDeviceClass.ENERGY,
        native_unit=UnitOfEnergy.KILO_WATT_HOUR,
        field="usage_lv",
        coordinator, key="electricity_consumption", name="Electricity consumption",
        device_class=SensorDeviceClass.ENERGY,
        native_unit=UnitOfEnergy.KILO_WATT_HOUR, field="usage_lv",
        contract_type="electricity",
    )

    assert sensor.native_value == 5.25
    assert sensor.last_reset == datetime(2026, 12, 2, tzinfo=dt_util.get_time_zone(hass.config.time_zone))
    assert sensor.extra_state_attributes["usage_tlv_kwh"] == 2.5
    assert sensor.extra_state_attributes["peak_offpeak"] == [
        {"is_peak": True, "usage_lv_kwh": 3.0, "usage_tlv_kwh": 1.0}
    ]


async def test_gas_sensor_value(hass: HomeAssistant) -> None:
    """Gas sensor exposes cubic metres."""
    coordinator = TinqeDataUpdateCoordinator(hass, None)
    coordinator.data = {"gas": {"usage": 1.75}}
    sensor = TinqeUsageSensor(
        coordinator,
        key="gas_consumption",
        name="Gas consumption",
        device_class=SensorDeviceClass.GAS,
        native_unit="m³",
        field="usage",
        coordinator, key="gas_consumption", name="Gas consumption",
        device_class=SensorDeviceClass.GAS,
        native_unit=UnitOfVolume.CUBIC_METERS, field="usage",
        contract_type="gas",
    )

    assert sensor.native_value == 1.75


async def test_sensor_returns_none_for_missing_or_invalid_values(
    hass: HomeAssistant,
) -> None:
    """Missing and non-numeric API values are not exposed as measurements."""
    coordinator = TinqeDataUpdateCoordinator(hass, None)
    coordinator.data = {"gas": {"usage": "not-a-number"}}
    sensor = TinqeUsageSensor(
        coordinator,
        key="gas_consumption",
        name="Gas consumption",
        device_class=SensorDeviceClass.GAS,
        native_unit="m³",
        field="usage",
async def test_sensor_returns_none_for_invalid_values(hass: HomeAssistant) -> None:
    """Non-numeric API values are not exposed as measurements."""
    coordinator = TinqeDataUpdateCoordinator(hass, None)
    coordinator.data = {"gas": {"usage": "not-a-number"}}
    sensor = TinqeUsageSensor(
        coordinator, key="gas_consumption", name="Gas consumption",
        device_class=SensorDeviceClass.GAS,
        native_unit=UnitOfVolume.CUBIC_METERS, field="usage",
        contract_type="gas",
    )

    assert sensor.native_value is None

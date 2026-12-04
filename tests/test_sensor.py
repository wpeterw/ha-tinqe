"""Tests for Tinqe usage and electricity price sensors."""
from __future__ import annotations

from datetime import datetime, timedelta
from unittest.mock import MagicMock

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.tinqe.api import TinqeApi
from custom_components.tinqe.coordinator import TinqeDataUpdateCoordinator
from custom_components.tinqe.models import (
    CoordinatorData,
    EnergyContract,
    PricePoint,
    UsageBreakdown,
    UsageRecord,
)
from custom_components.tinqe.sensor import (
    TinqeElectricityPriceSensor,
    TinqeUsageSensor,
    USAGE_SENSOR_DESCRIPTIONS,
)


async def test_electricity_sensor_value_and_attributes(hass: HomeAssistant) -> None:
    """Electricity sensor exposes import, export, and tariff breakdown."""
    coordinator = TinqeDataUpdateCoordinator(hass, MagicMock(spec=TinqeApi))
    coordinator.data = CoordinatorData(
        energy_available=None,
        contract=EnergyContract(
            electricity_ean="electricity-ean",
            gas_ean=None,
        ),
        electricity=UsageRecord(
            datetime="2026-12-02T00:00:00",
            usage_lv=5.25,
            usage_tlv=2.5,
            costs_lv=1.2,
            costs_tlv=0.3,
            children=(UsageBreakdown(is_peak=True, usage_lv=3.0, usage_tlv=1.0),),
        ),
        gas=None,
        electricity_prices=None,
        electricity_error=None,
        gas_error=None,
        electricity_prices_error=None,
    )
    sensor = TinqeUsageSensor(
        coordinator,
        USAGE_SENSOR_DESCRIPTIONS[0],
    )
    sensor.hass = hass

    assert sensor.native_value == 5.25
    assert sensor.last_reset == datetime(
        2026,
        12,
        2,
        tzinfo=dt_util.get_time_zone(hass.config.time_zone),
    )
    assert sensor.extra_state_attributes["usage_tlv_kwh"] == 2.5
    assert sensor.extra_state_attributes["peak_offpeak"] == [
        {"is_peak": True, "usage_lv_kwh": 3.0, "usage_tlv_kwh": 1.0}
    ]


async def test_gas_sensor_value(hass: HomeAssistant) -> None:
    """Gas sensor exposes cubic metres."""
    coordinator = TinqeDataUpdateCoordinator(hass, MagicMock(spec=TinqeApi))
    coordinator.data = CoordinatorData(
        energy_available=None,
        contract=EnergyContract(electricity_ean=None, gas_ean="gas-ean"),
        electricity=None,
        gas=UsageRecord(usage=1.75),
        electricity_prices=None,
        electricity_error=None,
        gas_error=None,
        electricity_prices_error=None,
    )
    sensor = TinqeUsageSensor(
        coordinator,
        USAGE_SENSOR_DESCRIPTIONS[2],
    )

    assert sensor.native_value == 1.75


async def test_sensor_returns_none_for_invalid_values(hass: HomeAssistant) -> None:
    """Non-numeric API values are not exposed as measurements."""
    coordinator = TinqeDataUpdateCoordinator(hass, MagicMock(spec=TinqeApi))
    coordinator.data = CoordinatorData(
        energy_available=None,
        contract=EnergyContract(electricity_ean=None, gas_ean="gas-ean"),
        electricity=None,
        gas=UsageRecord(),
        electricity_prices=None,
        electricity_error=None,
        gas_error=None,
        electricity_prices_error=None,
    )
    sensor = TinqeUsageSensor(
        coordinator,
        USAGE_SENSOR_DESCRIPTIONS[2],
    )

    assert sensor.native_value is None


async def test_electricity_price_sensor_converts_and_exposes_curve(
    hass: HomeAssistant,
) -> None:
    """Prices are divided by ten and exposed in EUR/kWh."""
    now = dt_util.now().replace(minute=0, second=0, microsecond=0)
    coordinator = TinqeDataUpdateCoordinator(hass, MagicMock(spec=TinqeApi))
    coordinator.data = CoordinatorData(
        energy_available=None,
        contract=EnergyContract(
            electricity_ean="electricity-ean",
            gas_ean=None,
        ),
        electricity=None,
        gas=None,
        electricity_prices=(
            PricePoint(
                datetime=(now - timedelta(hours=1)).isoformat(),
                price=2.5,
            ),
            PricePoint(
                datetime=(now + timedelta(hours=1)).isoformat(),
                price=3.0,
            ),
        ),
        electricity_error=None,
        gas_error=None,
        electricity_prices_error=None,
    )
    sensor = TinqeElectricityPriceSensor(coordinator)
    sensor.hass = hass

    assert sensor.native_value == 0.25
    assert sensor.native_unit_of_measurement == "€/kWh"
    assert sensor.extra_state_attributes["prices"] == [
        {
            "datetime": (now - timedelta(hours=1)).isoformat(),
            "price_eur_per_kwh": 0.25,
        },
        {
            "datetime": (now + timedelta(hours=1)).isoformat(),
            "price_eur_per_kwh": 0.3,
        },
    ]


async def test_electricity_price_sensor_handles_invalid_records(
    hass: HomeAssistant,
) -> None:
    """Invalid price records are ignored."""
    coordinator = TinqeDataUpdateCoordinator(hass, MagicMock(spec=TinqeApi))
    coordinator.data = CoordinatorData(
        energy_available=None,
        contract=EnergyContract(
            electricity_ean="electricity-ean",
            gas_ean=None,
        ),
        electricity=None,
        gas=None,
        electricity_prices=(PricePoint(datetime="not-a-date", price=2.5),),
        electricity_error=None,
        gas_error=None,
        electricity_prices_error=None,
    )
    sensor = TinqeElectricityPriceSensor(coordinator)
    sensor.hass = hass

    assert sensor.native_value is None
    assert sensor.extra_state_attributes == {}

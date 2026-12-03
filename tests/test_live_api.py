"""Opt-in smoke test against the live Tinqe API.

This test is skipped unless TINQE_USERNAME and TINQE_PASSWORD are configured.
It deliberately avoids printing credentials, tokens, EANs, or raw API payloads.
"""
from __future__ import annotations

import os

import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.tinqe.api import TinqeApi


@pytest.mark.asyncio
async def test_live_tinqe_account(hass):
    """Authenticate and read the account profile and available daily readings."""
    username = os.environ.get("TINQE_USERNAME")
    password = os.environ.get("TINQE_PASSWORD")
    if not username or not password:
        pytest.skip("Live Tinqe credentials are not configured")

    api = TinqeApi(async_get_clientsession(hass))
    await api.async_login(username, password)

    energy = await api.async_get_energy()
    assert isinstance(energy, dict), "Tinqe returned an unexpected energy profile"

    contracts = energy.get("super_contracts") or []
    assert isinstance(contracts, list), "Tinqe returned invalid contract data"
    if not contracts:
        pytest.skip("The account has no energy contracts to test")

    contract = contracts[0]
    assert isinstance(contract, dict), "Tinqe returned an invalid contract"

    checked_meters = 0
    for fuel, usage_method, last_day_method in (
        ("electricity", "electricity_contract", api.async_get_electricity_last_known_day),
        ("gas", "gas_contract", api.async_get_gas_last_known_day),
    ):
        meter = contract.get(usage_method)
        if not isinstance(meter, dict):
            continue
        ean = meter.get("ean")
        if not isinstance(ean, str) or not ean:
            continue

        record = await last_day_method(ean)
        assert isinstance(record, dict), (
            f"Tinqe returned an invalid {fuel} last-known-day response"
        )
        checked_meters += 1

    assert checked_meters > 0, "No usable electricity or gas meter was found"

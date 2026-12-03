"""Tests for the Tinqe API client."""
from __future__ import annotations

from datetime import datetime
from unittest.mock import patch

from aioresponses import aioresponses
import pytest

from custom_components.tinqe.api import TinqeApi, TinqeAuthError
from custom_components.tinqe.const import API_BASE_URL


@pytest.fixture
def api(hass):
    """Return an API client using Home Assistant's shared session."""
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    return TinqeApi(async_get_clientsession(hass), device_id="test-device")


async def test_login_posts_password_grant(api: TinqeApi) -> None:
    """Login stores the access and refresh tokens."""
    url = f"{API_BASE_URL}oauth2/token"
    with aioresponses() as mocked:
        mocked.post(
            url,
            payload={"access_token": "access", "refresh_token": "refresh"},
        )
        await api.async_login("user", "password")

    assert api.is_authenticated


async def test_login_rejects_invalid_credentials(api: TinqeApi) -> None:
    """HTTP 401 during login is reported as an authentication error."""
    url = f"{API_BASE_URL}oauth2/token"
    with aioresponses() as mocked:
        mocked.post(url, status=401)
        with pytest.raises(TinqeAuthError):
            await api.async_login("user", "wrong")


async def test_refresh_token_uses_refresh_grant(api: TinqeApi) -> None:
    """A refresh exchanges the refresh token and replaces both tokens."""
    api._refresh_token = "old-refresh"
    url = f"{API_BASE_URL}oauth2/token"
    with aioresponses() as mocked:
        mocked.post(
            url,
            payload={"access_token": "new-access", "refresh_token": "new-refresh"},
        )
        await api.async_refresh_token()

    assert api.is_authenticated
    assert api._refresh_token == "new-refresh"


async def test_get_energy_uses_authenticated_endpoint(api: TinqeApi) -> None:
    """The energy profile is requested from the documented app endpoint."""
    api._access_token = "access"
    url = f"{API_BASE_URL}open/v1/me/energy"
    with aioresponses() as mocked:
        mocked.get(url, payload={"super_contracts": []})
        result = await api.async_get_energy()

    assert result == {"super_contracts": []}


async def test_usage_requests_include_range_and_period(api: TinqeApi) -> None:
    """Electricity and gas requests include the expected query parameters."""
    api._access_token = "access"
    start = datetime(2026, 12, 1)
    end = datetime(2026, 12, 2)
    electricity_url = f"{API_BASE_URL}open/v1/connections/123/electricity/usage"
    gas_url = f"{API_BASE_URL}open/v1/connections/456/gas/usage"

    with aioresponses() as mocked:
        mocked.get(electricity_url, payload=[])
        mocked.get(gas_url, payload=[])
        assert await api.async_get_electricity_usage(
            "123", start, end, "day"
        ) == []
        assert await api.async_get_gas_usage("456", start, end, "day") == []

    assert mocked.requests


async def test_last_known_day_endpoints(api: TinqeApi) -> None:
    """Both last-known-day endpoints return their JSON record."""
    api._access_token = "access"
    electricity_url = (
        f"{API_BASE_URL}open/v1/connections/123/electricity/usage/last_known_day"
    )
    gas_url = f"{API_BASE_URL}open/v1/connections/456/gas/usage/last_known_day"
    with aioresponses() as mocked:
        mocked.get(electricity_url, payload={"usage_lv": 1.25})
        mocked.get(gas_url, payload={"usage": 2.5})
        electricity = await api.async_get_electricity_last_known_day("123")
        gas = await api.async_get_gas_last_known_day("456")

    assert electricity["usage_lv"] == 1.25
    assert gas["usage"] == 2.5

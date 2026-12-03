"""Tests for the Tinqe API client."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Self, cast

from aiohttp import ClientSession
import pytest

from custom_components.tinqe.api import TinqeApi, TinqeAuthError
from custom_components.tinqe.const import API_BASE_URL


class _FakeResponse:
    """Minimal async response context manager for API tests."""

    def __init__(self, status: int = 200, payload: Any = None) -> None:
        self.status = status
        self._payload = payload

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    def raise_for_status(self) -> None:
        if self.status >= 400:
            raise RuntimeError(f"HTTP {self.status}")

    async def json(self) -> Any:
        return self._payload


class _FakeSession:
    """Record requests and return configured responses."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, str, dict[str, Any]]] = []
        self.responses: list[_FakeResponse] = []

    def post(self, url: str, **kwargs: Any) -> _FakeResponse:
        self.requests.append(("POST", url, kwargs))
        return self.responses.pop(0)

    def request(self, method: str, url: str, **kwargs: Any) -> _FakeResponse:
        self.requests.append((method, url, kwargs))
        return self.responses.pop(0)


@pytest.fixture
def api() -> tuple[TinqeApi, _FakeSession]:
    """Return an API client using a fake HTTP session."""
    session = _FakeSession()
    return TinqeApi(cast(ClientSession, session), device_id="test-device"), session


async def test_login_posts_password_grant(
    api: tuple[TinqeApi, _FakeSession],
) -> None:
    """Login stores the access and refresh tokens."""
    client, session = api
    session.responses.append(
        _FakeResponse(
            payload={"access_token": "access", "refresh_token": "refresh"}
        )
    )

    await client.async_login("user", "password")

    assert client.is_authenticated
    assert session.requests[0][0:2] == ("POST", f"{API_BASE_URL}oauth2/token")


async def test_login_rejects_invalid_credentials(
    api: tuple[TinqeApi, _FakeSession],
) -> None:
    """HTTP 401 during login is reported as an authentication error."""
    client, session = api
    session.responses.append(_FakeResponse(status=401))

    with pytest.raises(TinqeAuthError):
        await client.async_login("user", "wrong")


async def test_refresh_token_uses_refresh_grant(
    api: tuple[TinqeApi, _FakeSession],
) -> None:
    """A refresh exchanges the refresh token and replaces both tokens."""
    client, session = api
    client._refresh_token = "old-refresh"
    session.responses.append(
        _FakeResponse(
            payload={"access_token": "new-access", "refresh_token": "new-refresh"}
        )
    )

    await client.async_refresh_token()

    assert client.is_authenticated
    assert client._refresh_token == "new-refresh"


async def test_get_energy_uses_authenticated_endpoint(
    api: tuple[TinqeApi, _FakeSession],
) -> None:
    """The energy profile is requested from the documented app endpoint."""
    client, session = api
    client._access_token = "access"
    session.responses.append(_FakeResponse(payload={"super_contracts": []}))

    result = await client.async_get_energy()

    assert result == {"super_contracts": []}
    assert session.requests[0][0:2] == (
        "GET",
        f"{API_BASE_URL}open/v1/me/energy",
    )


async def test_get_electricity_prices_uses_public_price_endpoint(
    api: tuple[TinqeApi, _FakeSession],
) -> None:
    """Day-ahead prices are fetched without an EAN or query parameters."""
    client, session = api
    client._access_token = "access"
    payload = [{"datetime": "2026-12-03T00:00:00", "price": 2.5}]
    session.responses.append(_FakeResponse(payload=payload))

    assert await client.async_get_electricity_prices() == payload
    assert session.requests[0][0:2] == (
        "GET",
        f"{API_BASE_URL}open/v1/electricity/prices",
    )
    assert session.requests[0][2]["params"] is None


async def test_usage_requests_include_range_and_period(
    api: tuple[TinqeApi, _FakeSession],
) -> None:
    """Electricity and gas requests include the expected query parameters."""
    client, session = api
    client._access_token = "access"
    session.responses.extend([_FakeResponse(payload=[]), _FakeResponse(payload=[])])
    start = datetime(2026, 12, 1)
    end = datetime(2026, 12, 2)

    assert await client.async_get_electricity_usage(
        "123", start, end, "day"
    ) == []
    assert await client.async_get_gas_usage("456", start, end, "day") == []

    assert len(session.requests) == 2
    assert session.requests[0][2]["params"] == {
        "datetime_from": start.isoformat(),
        "datetime_to": end.isoformat(),
        "by": "day",
    }


async def test_last_known_day_endpoints(
    api: tuple[TinqeApi, _FakeSession],
) -> None:
    """Both last-known-day endpoints return their JSON record."""
    client, session = api
    client._access_token = "access"
    session.responses.extend(
        [
            _FakeResponse(payload={"usage_lv": 1.25}),
            _FakeResponse(payload={"usage": 2.5}),
        ]
    )

    electricity = await client.async_get_electricity_last_known_day("123")
    gas = await client.async_get_gas_last_known_day("456")

    assert electricity["usage_lv"] == 1.25
    assert gas["usage"] == 2.5

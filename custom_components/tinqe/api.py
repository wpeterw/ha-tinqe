"""Async API client for the Tinqe service.

The OAuth client credentials below are embedded in the publicly distributed
Tinqe Android application. They are application identifiers, not user
credentials. User passwords and tokens must never be logged.
"""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any
from uuid import uuid4

from aiohttp import ClientError, ClientResponseError, ClientSession

from .const import API_BASE_URL, CLIENT_ID, CLIENT_SECRET, USER_AGENT


class TinqeApiError(Exception):
    """Base exception for Tinqe API errors."""


class TinqeAuthError(TinqeApiError):
    """Authentication failed."""


class TinqeApi:
    """Small async client handling Tinqe authentication and requests."""

    def __init__(self, session: ClientSession, device_id: str | None = None) -> None:
        self._session = session
        self._device_id = device_id or str(uuid4())
        self._access_token: str | None = None
        self._refresh_token: str | None = None
        self._refresh_lock = asyncio.Lock()

    @property
    def device_id(self) -> str:
        """Return the client device identifier."""
        return self._device_id

    @property
    def is_authenticated(self) -> bool:
        """Return whether an access token is available."""
        return self._access_token is not None

    def _headers(self, authenticated: bool = False) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "x-device-id": self._device_id,
        }
        if authenticated and self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers

    async def _token_request(self, data: dict[str, str]) -> None:
        """Exchange credentials or a refresh token for a new token pair."""
        try:
            async with self._session.post(
                f"{API_BASE_URL}oauth2/token",
                data=data,
                headers=self._headers(),
            ) as response:
                if response.status in (400, 401):
                    raise TinqeAuthError(
                        "Tinqe rejected the supplied credentials or token"
                    )
                response.raise_for_status()
                payload: dict[str, Any] = await response.json()
        except TinqeAuthError:
            raise
        except (ClientError, TimeoutError, ValueError) as err:
            raise TinqeApiError("Unable to communicate with Tinqe") from err

        access_token = payload.get("access_token")
        refresh_token = payload.get("refresh_token")
        if not isinstance(access_token, str) or not isinstance(refresh_token, str):
            raise TinqeApiError("Tinqe returned an invalid token response")

        self._access_token = access_token
        self._refresh_token = refresh_token

    async def async_login(self, username: str, password: str) -> None:
        """Authenticate with the user's Tinqe account."""
        await self._token_request(
            {
                "username": username,
                "password": password,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "grant_type": "password",
            }
        )

    async def async_refresh_token(self) -> None:
        """Refresh the access token, serializing concurrent refresh attempts."""
        async with self._refresh_lock:
            if not self._refresh_token:
                raise TinqeAuthError("No Tinqe refresh token is available")
            await self._token_request(
                {
                    "refresh_token": self._refresh_token,
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "grant_type": "refresh_token",
                }
            )

    async def async_request(
        self,
        path: str,
        *,
        method: str = "GET",
        params: dict[str, str] | None = None,
    ) -> Any:
        """Perform an authenticated request and refresh once after HTTP 401."""
        if not self._access_token:
            raise TinqeAuthError("The Tinqe client is not authenticated")

        url = f"{API_BASE_URL}open/v1/{path.lstrip('/')}"
        request_headers = self._headers(authenticated=True)

        try:
            async with self._session.request(
                method, url, headers=request_headers, params=params
            ) as response:
                if response.status == 401:
                    await self.async_refresh_token()
                    async with self._session.request(
                        method,
                        url,
                        headers=self._headers(authenticated=True),
                        params=params,
                    ) as retry_response:
                        retry_response.raise_for_status()
                        return await retry_response.json()
                response.raise_for_status()
                return await response.json()
        except TinqeAuthError:
            raise
        except ClientResponseError as err:
            if err.status in (400, 401, 403):
                raise TinqeAuthError(
                    f"Tinqe rejected the request (HTTP {err.status})"
                ) from err
            raise TinqeApiError(
                f"Tinqe API request failed (HTTP {err.status})"
            ) from err
        except (ClientError, TimeoutError, ValueError) as err:
            raise TinqeApiError("Unable to communicate with Tinqe") from err

    async def async_get_energy(self) -> Any:
        """Return the authenticated user energy profile and its contracts."""
        return await self.async_request("me/energy")

    async def async_get_electricity_prices(self) -> Any:
        """Return the day-ahead electricity prices."""
        return await self.async_request("electricity/prices")

    async def async_get_electricity_usage(
        self, ean: str, start: datetime, end: datetime, period: str
    ) -> Any:
        """Return electricity usage for an EAN and period."""
        return await self._async_get_usage(
            ean, "electricity", start, end, period
        )

    async def async_get_electricity_last_known_day(self, ean: str) -> Any:
        """Return the last known electricity usage day."""
        return await self._async_get_last_known_day(ean, "electricity")

    async def async_get_gas_usage(
        self, ean: str, start: datetime, end: datetime, period: str
    ) -> Any:
        """Return gas usage for an EAN and period."""
        return await self._async_get_usage(
            ean, "gas", start, end, period
        )

    async def async_get_gas_last_known_day(self, ean: str) -> Any:
        """Return the last known gas usage day."""
        return await self._async_get_last_known_day(ean, "gas")

    async def _async_get_usage(
        self,
        ean: str,
        contract_type: str,
        start: datetime,
        end: datetime,
        period: str,
    ) -> Any:
        """Return usage for an EAN and contract type over a period."""
        return await self.async_request(
            f"connections/{ean}/{contract_type}/usage",
            params={
                "datetime_from": start.isoformat(),
                "datetime_to": end.isoformat(),
                "by": period,
            },
        )

    async def _async_get_last_known_day(self, ean: str, contract_type: str) -> Any:
        """Return the last known usage day for an EAN and contract type."""
        return await self.async_request(
            f"connections/{ean}/{contract_type}/usage/last_known_day"
        )

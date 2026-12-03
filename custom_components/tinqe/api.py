"""Async API client for the Tinqe service.

The OAuth client credentials below are embedded in the publicly distributed
Tinqe Android application. They are application identifiers, not user
credentials. User passwords and tokens must never be logged.
"""
from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

from aiohttp import ClientError, ClientSession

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
                    raise TinqeAuthError("Tinqe rejected the supplied credentials or token")
                response.raise_for_status()
                payload: dict[str, Any] = await response.json()
        except TinqeAuthError:
            raise
        except (ClientError, asyncio.TimeoutError, ValueError) as err:
            raise TinqeApiError("Unable to communicate with Tinqe") from err

        access_token = payload.get("access_token")
        refresh_token = payload.get("refresh_token")
        if not isinstance(access_token, str) or not isinstance(refresh_token, str):
            raise TinqeApiError("Tinqe returned an invalid token response")

        # Tinqe rotates both tokens on refresh; always replace the pair together.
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

    async def async_request(self, path: str, **kwargs: Any) -> Any:
        """Perform an authenticated request.

        Endpoint paths and response schemas are intentionally not guessed here;
        service methods will be added after the Android Retrofit declarations
        have been inspected.
        """
        if not self._access_token:
            raise TinqeAuthError("The Tinqe client is not authenticated")

        url = f"{API_BASE_URL}{path.lstrip('/')}"
        async with self._session.request(
            kwargs.pop("method", "GET"),
            url,
            headers={**self._headers(authenticated=True), **kwargs.pop("headers", {})},
            **kwargs,
        ) as response:
            if response.status == 401:
                await self.async_refresh_token()
                async with self._session.request(
                    "GET",
                    url,
                    headers=self._headers(authenticated=True),
                    **kwargs,
                ) as retry_response:
                    retry_response.raise_for_status()
                    return await retry_response.json()
            response.raise_for_status()
            return await response.json()

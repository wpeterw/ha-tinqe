"""Opt-in smoke test against the live Tinqe API."""

from __future__ import annotations

import os
import socket

from aiohttp import ClientSession
import pytest
import pytest_socket
from dotenv import load_dotenv
import pytest_homeassistant_custom_component.plugins as ha_plugins

from custom_components.tinqe.api import TinqeApi


@pytest.fixture
def live_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Allow connections to the Tinqe API for this test only."""

    # Restore the original DNS resolver patched by Home Assistant.
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        ha_plugins._real_getaddrinfo,
    )

    # Re-enable sockets and allow only the Tinqe API hostname.
    pytest_socket.enable_socket()
    pytest_socket.socket_allow_hosts(["api.tinqe.nl"])


@pytest.mark.asyncio
async def test_live_tinqe_account(live_network: None) -> None:
    """Authenticate against the live Tinqe service."""
    load_dotenv()

    if os.environ.get("TINQE_RUN_LIVE_API") != "1":
        pytest.skip("Live Tinqe test is not enabled")

    username = os.environ.get("TINQE_USERNAME")
    password = os.environ.get("TINQE_PASSWORD")

    if not username or not password:
        pytest.skip("Live Tinqe credentials are not configured")

    async with ClientSession() as session:
        api = TinqeApi(session)
        await api.async_login(username, password)

        assert api.is_authenticated

"""Opt-in smoke test against the live Tinqe API."""

from __future__ import annotations

import os

import pytest
from aiohttp import ClientSession
from dotenv import load_dotenv
from pytest_socket import socket_allow_hosts

from custom_components.tinqe.api import TinqeApi


@pytest.mark.asyncio
async def test_live_tinqe_account(socket_enabled) -> None:
    """Authenticate against the live Tinqe service."""
    load_dotenv()
    socket_allow_hosts(
        ["127.0.0.1", "localhost", "::1", "0.0.0.0/0", "::/0"],
        allow_unix_socket=True,
    )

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

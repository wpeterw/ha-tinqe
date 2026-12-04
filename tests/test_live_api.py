"""Opt-in smoke test against the live Tinqe API."""

from __future__ import annotations

import os
from aiohttp import ClientSession
import pytest
from dotenv import load_dotenv

from custom_components.tinqe.api import TinqeApi


@pytest.mark.asyncio
@pytest.mark.enable_socket
async def test_live_tinqe_account(socket_enabled: None) -> None:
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

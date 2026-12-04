"""Shared fixtures for Tinqe tests."""

from __future__ import annotations

import pytest
from pytest_socket import enable_socket, socket_allow_hosts


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(request):
    """Enable loading custom integrations in Home Assistant tests."""
    try:
        request.getfixturevalue("enable_custom_integrations")
    except pytest.FixtureLookupError:
        pass


@pytest.fixture
def socket_enabled() -> None:
    """Allow the explicitly opted-in live API test to use external sockets."""
    enable_socket()
    socket_allow_hosts(["0.0.0.0/0", "::/0"], allow_unix_socket=True)

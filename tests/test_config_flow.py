"""Tests for the Tinqe config flow."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.tinqe.api import TinqeApiError, TinqeAuthError
from custom_components.tinqe.const import DOMAIN


@pytest.fixture
def mock_login():
    """Mock successful Tinqe authentication."""
    with patch(
        "custom_components.tinqe.config_flow.TinqeApi.async_login",
        new_callable=AsyncMock,
    ) as mock:
        yield mock


@pytest.mark.usefixtures("mock_login")
async def test_user_flow_success(hass: HomeAssistant, mock_login: AsyncMock) -> None:
    """A valid account creates a config entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_USERNAME: "person@example.com", CONF_PASSWORD: "secret"},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "person@example.com"
    assert result["data"] == {
        CONF_USERNAME: "person@example.com",
        CONF_PASSWORD: "secret",
    }
    assert result["result"].unique_id == "person@example.com"
    mock_login.assert_any_await("person@example.com", "secret")


@pytest.mark.parametrize(
    ("exception", "error"),
    [
        (TinqeAuthError("invalid credentials"), "invalid_auth"),
        (TinqeApiError("service unavailable"), "cannot_connect"),
    ],
)
async def test_user_flow_errors_can_be_retried(
    hass: HomeAssistant,
    mock_login: AsyncMock,
    exception: Exception,
    error: str,
) -> None:
    """A failed attempt shows an error and can subsequently succeed."""
    mock_login.side_effect = [exception, None]
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_USERNAME: "person@example.com", CONF_PASSWORD: "secret"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_USERNAME: "person@example.com", CONF_PASSWORD: "secret"},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_flow_aborts_duplicate(
    hass: HomeAssistant, mock_login: AsyncMock
) -> None:
    """An account cannot be configured more than once."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="person@example.com",
        unique_id="person@example.com",
        data={CONF_USERNAME: "person@example.com", CONF_PASSWORD: "secret"},
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_USERNAME: "PERSON@example.com", CONF_PASSWORD: "secret"},
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_updates_password(
    hass: HomeAssistant, mock_login: AsyncMock
) -> None:
    """Reauthentication validates and stores the updated password."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="person@example.com",
        unique_id="person@example.com",
        data={CONF_USERNAME: "person@example.com", CONF_PASSWORD: "old-secret"},
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={
            "source": config_entries.SOURCE_REAUTH,
            "entry_id": entry.entry_id,
        },
        data=entry.data,
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reauth_confirm"
    mock_login.reset_mock()

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_PASSWORD: "new-secret"},
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_PASSWORD] == "new-secret"
    assert mock_login.await_args_list[-1].args == (
        "person@example.com",
        "new-secret",
    )

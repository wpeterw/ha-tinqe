"""Base entity for Tinqe."""
from __future__ import annotations

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TinqeDataUpdateCoordinator


class TinqeEntity(CoordinatorEntity[TinqeDataUpdateCoordinator]):
    """Base class for Tinqe entities."""

    _attr_has_entity_name = True
    _attr_device_info = DeviceInfo(
        identifiers={(DOMAIN, "account")},
        name="Tinqe",
        manufacturer="Enviem",
        model="Energy monitoring",
    )

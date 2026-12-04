"""Pydantic models for normalized Tinqe data."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


def _number(value: Any) -> float | None:
    """Return an API number as a float."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


class UsageBreakdown(BaseModel):
    """Represent one peak or off-peak usage breakdown."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    is_peak: bool | None = None
    usage_lv: float | None = None
    usage_tlv: float | None = None

    @field_validator("usage_lv", "usage_tlv", mode="before")
    @classmethod
    def coerce_number(cls, value: Any) -> float | None:
        """Normalize numeric API fields."""
        return _number(value)


class UsageRecord(BaseModel):
    """Represent a normalized latest-known-day usage record."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    datetime: str | None = None
    usage_lv: float | None = None
    usage_tlv: float | None = None
    usage: float | None = None
    costs_lv: float | None = None
    costs_tlv: float | None = None
    costs: float | None = None
    children: tuple[UsageBreakdown, ...] = ()

    @field_validator(
        "usage_lv",
        "usage_tlv",
        "usage",
        "costs_lv",
        "costs_tlv",
        "costs",
        mode="before",
    )
    @classmethod
    def coerce_number(cls, value: Any) -> float | None:
        """Normalize numeric API fields."""
        return _number(value)

    @field_validator("children", mode="before")
    @classmethod
    def normalize_children(cls, value: Any) -> list[Any]:
        """Keep only structured usage breakdowns."""
        return (
            [
                item
                for item in value
                if isinstance(item, (dict, UsageBreakdown))
            ]
            if isinstance(value, (list, tuple))
            else []
        )

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> UsageRecord:
        """Create a usage record from an API payload."""
        return cls.model_validate(payload)


class PricePoint(BaseModel):
    """Represent one normalized electricity price point."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    datetime: str
    price: float

    @field_validator("price", mode="before")
    @classmethod
    def coerce_number(cls, value: Any) -> float | None:
        """Normalize the API price."""
        return _number(value)

    @classmethod
    def from_payload(cls, payload: Any) -> PricePoint | None:
        """Create a price point from an API payload."""
        if not isinstance(payload, dict):
            return None
        try:
            return cls.model_validate(payload)
        except ValidationError:
            return None


class EnergyContract(BaseModel):
    """Represent the EANs configured in the first energy contract."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    electricity_ean: str | None = None
    gas_ean: str | None = None

    @classmethod
    def from_payload(cls, payload: Any) -> EnergyContract:
        """Create an energy contract from an API payload."""
        if not isinstance(payload, dict):
            return cls()
        electricity = payload.get("electricity_contract")
        gas = payload.get("gas_contract")
        return cls(
            electricity_ean=_ean(electricity),
            gas_ean=_ean(gas),
        )


class EnergyProfile(BaseModel):
    """Represent the normalized Tinqe energy profile."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    energy_available: bool | None = None
    contract: EnergyContract = Field(default_factory=EnergyContract)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> EnergyProfile:
        """Create an energy profile from an API payload."""
        contracts = payload.get("super_contracts")
        contract = contracts[0] if isinstance(contracts, list) and contracts else {}
        return cls(
            energy_available=(
                payload.get("energy_available")
                if isinstance(payload.get("energy_available"), bool)
                else None
            ),
            contract=EnergyContract.from_payload(contract),
        )


def _ean(contract: Any) -> str | None:
    """Return a validated EAN from a contract payload."""
    if not isinstance(contract, dict):
        return None
    value = contract.get("ean")
    return value if isinstance(value, str) and value else None


class CoordinatorData(BaseModel):
    """Represent the normalized data exposed by the coordinator."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    energy_available: bool | None
    contract: EnergyContract
    electricity: UsageRecord | None
    gas: UsageRecord | None
    electricity_prices: tuple[PricePoint, ...] | None
    electricity_error: str | None
    gas_error: str | None
    electricity_prices_error: str | None

    @property
    def electricity_ean(self) -> str | None:
        """Return the configured electricity EAN."""
        return self.contract.electricity_ean

    @property
    def gas_ean(self) -> str | None:
        """Return the configured gas EAN."""
        return self.contract.gas_ean

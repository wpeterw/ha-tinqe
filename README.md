# Tinqe for Home Assistant

[![Tests](https://github.com/wpeterw/ha-tinqe/actions/workflows/tests.yaml/badge.svg?branch=main)](https://github.com/wpeterw/ha-tinqe/actions/workflows/tests.yaml)
[![HACS validation](https://github.com/wpeterw/ha-tinqe/actions/workflows/validate.yaml/badge.svg?branch=main)](https://github.com/wpeterw/ha-tinqe/actions/workflows/validate.yaml)

A custom Home Assistant integration for monitoring electricity and gas consumption and day-ahead electricity prices from Tinqe (Enviem).

> **Development status:** this integration is under active development. Authentication and API responses still need validation against a live Tinqe account. Do not use its readings for billing or financial decisions.

## Supported data

- Latest known daily electricity consumption and feed-in (kWh)
- Latest known daily gas consumption (m³)
- Electricity peak/off-peak breakdown and costs as additional attributes
- Day-ahead electricity prices (€/kWh), including the available price curve
- Data refresh every 30 minutes
- Fuel prices are not included

## Installation

The integration is distributed as a custom integration through HACS. In HACS, open **Integrations**, select the menu, choose **Custom repositories**, add `wpeterw/ha-tinqe` with category **Integration**, and install **Tinqe**.

Alternatively, copy the `custom_components/tinqe` directory into your Home Assistant `custom_components` directory. Restart Home Assistant and add **Tinqe** through **Settings → Devices & services → Add integration**.

## Configuration

Add the **Tinqe** integration from **Settings → Devices & services → Add integration** and enter your Tinqe account credentials.

## Development

The API endpoints and response fields were reverse-engineered from the official Android application. Automated tests mock the Tinqe service and do not require a Tinqe account. Live authentication and responses still need validation against a live account.

Install the development dependencies with uv and run the checks:

```bash
uv sync --dev
uv run pytest --cov=custom_components.tinqe --cov-report=term-missing
uv run ruff check .
uv run ty check
```

The API client is currently part of this repository. Extracting it into a separately versioned Python package is planned before a Home Assistant Core submission.

## Removing the integration

Remove **Tinqe** from **Settings → Devices & services**, then remove the custom integration files if it was installed manually. Removing the integration does not change your Tinqe account or energy contract.

Please report bugs and compatibility issues through [GitHub Issues](https://github.com/wpeterw/ha-tinqe/issues).

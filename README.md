# Tinqe for Home Assistant

A custom Home Assistant integration for monitoring electricity and gas consumption from Tinqe (Enviem).

> **Early development:** authentication and API responses have not yet been validated against a live Tinqe account. Do not rely on this integration for billing or financial decisions.

## Supported data

- Electricity consumption (kWh)
- Electricity feed-in (kWh)
- Gas consumption (m³)
- Latest known daily readings, refreshed every 30 minutes
- Peak/off-peak electricity breakdown exposed as sensor attributes

Electricity prices and fuel prices are intentionally out of scope.

## Installation

The integration is distributed as a custom integration through the Home Assistant Marketplace.

Until it is listed in the Marketplace catalog:

1. Open **Settings → Marketplace** in Home Assistant.
2. Select **Add from link**.
3. Enter `wpeterw/ha-tinqe`.
4. Add the repository and install **Tinqe**.

The repository can also be installed manually by copying `custom_components/tinqe` into the Home Assistant `custom_components` directory.

## Configuration

After installation, add the **Tinqe** integration from **Settings → Devices & services → Add integration** and enter your Tinqe account credentials.

## Development status

The API endpoints and response DTO fields were reverse-engineered from the official Android application. Automated tests and CI scaffolding are present, but have not yet been verified in a Home Assistant test environment. Live authentication and usage responses still need validation with a Tinqe account.

Please report bugs and compatibility issues through [GitHub Issues](https://github.com/wpeterw/ha-tinqe/issues).

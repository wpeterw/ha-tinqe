# Tinqe for Home Assistant

A Home Assistant integration for monitoring electricity and gas usage from Tinqe (Enviem).

> **Development status:** this integration is under active development. Authentication and API responses still need validation against a live Tinqe account. Do not use its readings for billing or financial decisions.
A custom Home Assistant integration for monitoring electricity and gas consumption from Tinqe (Enviem).

> **Early development:** authentication and API responses have not yet been validated against a live Tinqe account. Do not rely on this integration for billing or financial decisions.

## Supported data

- Daily electricity consumption (kWh)
- Daily electricity feed-in (kWh)
- Daily gas consumption (m³)
- Latest known daily readings, refreshed every 30 minutes
- Peak/off-peak electricity breakdown and costs as additional attributes
- No electricity-price or fuel-price functionality

## Installation

The integration is currently distributed as a custom integration. Install it through HACS by adding this repository as a custom repository in the **Integration** category, or copy the `custom_components/tinqe` directory into your Home Assistant `custom_components` directory. Restart Home Assistant and add **Tinqe** through **Settings → Devices & services → Add integration**.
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

Install the test dependencies and run the test suite:

```bash
python -m pip install -r requirements_test.txt
pytest --cov=custom_components.tinqe --cov-report=term-missing
```

The tests mock the Tinqe service; they do not require a Tinqe account.

The API endpoints and response fields were reverse-engineered from the official Android application. Live account testing is still outstanding. The API client is currently part of this repository; extracting it into a separately versioned Python package is planned before a Home Assistant Core submission.

## Removing the integration

Remove **Tinqe** from **Settings → Devices & services**, then remove the custom integration files if it was installed manually. Removing the integration does not change your Tinqe account or energy contract.
Please report bugs and compatibility issues through [GitHub Issues](https://github.com/wpeterw/ha-tinqe/issues).

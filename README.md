# Tinqe for Home Assistant

A Home Assistant integration for monitoring electricity and gas usage from Tinqe (Enviem).

> **Development status:** this integration is under active development. Authentication and API responses still need validation against a live Tinqe account. Do not use its readings for billing or financial decisions.

## Supported data

- Daily electricity consumption (kWh)
- Daily electricity feed-in (kWh)
- Daily gas consumption (m³)
- Latest known daily readings, refreshed every 30 minutes
- Peak/off-peak electricity breakdown and costs as additional attributes
- No electricity-price or fuel-price functionality

## Installation

The integration is currently distributed as a custom integration. Install it through HACS by adding this repository as a custom repository in the **Integration** category, or copy the `custom_components/tinqe` directory into your Home Assistant `custom_components` directory. Restart Home Assistant and add **Tinqe** through **Settings → Devices & services → Add integration**.

## Development

Install the test dependencies and run the test suite:

```bash
python -m pip install -r requirements_test.txt
pytest --cov=custom_components.tinqe --cov-report=term-missing
```

The tests mock the Tinqe service; they do not require a Tinqe account.

The API endpoints and response fields were reverse-engineered from the official Android application. Live account testing is still outstanding. The API client is currently part of this repository; extracting it into a separately versioned Python package is planned before a Home Assistant Core submission.

## Removing the integration

Remove **Tinqe** from **Settings → Devices & services**, then remove the custom integration files if it was installed manually. Removing the integration does not change your Tinqe account or energy contract.

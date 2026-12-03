# Tinqe for Home Assistant

A custom Home Assistant integration for Tinqe electricity and gas consumption.

> Early development: authentication and API responses have not yet been validated against a live Tinqe account. Do not rely on this integration for billing or financial decisions.

## Scope

- Electricity consumption (kWh)
- Electricity feed-in (kWh)
- Gas consumption (m³)
- Latest known daily readings, refreshed every 30 minutes
- Peak/off-peak electricity breakdown exposed as sensor attributes
- No electricity-price or fuel-price functionality

## Installation

The repository is structured for HACS installation. Until a release is published, install it as a custom repository in HACS (Integration category), or copy `custom_components/tinqe` into your Home Assistant `custom_components` directory.

## Development

The integration lives in `custom_components/tinqe`. The API endpoints and response DTO fields were reverse-engineered from the official Android application; live account testing and automated tests are still outstanding.

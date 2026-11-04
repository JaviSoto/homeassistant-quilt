# Home Assistant — Quilt (Unofficial)

Unofficial Home Assistant integration for Quilt HVAC.

## Features

- **Climate** entities for each Quilt space (mode + setpoint + current temperature).
- Optional **real-time-ish updates** via Quilt’s notifier stream, with polling fallback.
- **Light** entities for the thermostat/dial LEDs:
  - brightness + RGB color
  - animation/effects (Sparkle Fade / Twinkle Fade / Dance / Chase)
- **Fan** entities for each space (kept HA-only by default; see HomeKit notes).
- **Sensor** entities for paired Quilt Bluetooth remote sensors, including
  temperature, humidity, and battery level.
- Privacy-limited config-entry diagnostics with room, indoor-unit, and
  controller remote-sensor source freshness, online-rule results, and remote
  sensor RSSI. It omits sensor/system IDs, MAC addresses, raw Quilt payloads,
  credentials, settings, readings, and actuator values.

## Installation

Quilt is in the community catalog for Home Assistant Marketplace and HACS.
Home Assistant 2026.3 or newer is required.

Maintainer note: I have been using this integration in my own Home Assistant setup for a couple of months, and it has been working great.

Brand assets follow Home Assistant 2026.3+ custom integration guidance and are shipped in `custom_components/quilt/brand/`.

- **Home Assistant 2026.11 or newer**: open **Settings → Marketplace**, search for “Quilt”, and select **Install**. Continue with the setup form.
- **Home Assistant 2026.3–2026.10**: search for “Quilt” in HACS, download it, and restart Home Assistant. Then add the Quilt integration.
- **Manual**: copy `custom_components/quilt/` into your Home Assistant `/config/custom_components/quilt/`, then restart HA Core.

Home Assistant moves existing HACS installations to Marketplace automatically.
Your Quilt configuration and entities stay in place. Integration updates still require a Home Assistant restart.

## Setup

- In Home Assistant: **Settings → Devices & Services → Add Integration → Quilt**
- Enter your email, then the verification code Quilt emails you.

## Energy usage

- Exposes kWh **sensor** entities per space so you can graph usage.
- The “Energy last 7 days” sensor includes hourly bucket data in attributes (mirrors what the Quilt app shows).

## HomeKit notes

- HomeKit does **not** support “light effects” controls, so Quilt light animations will remain HA-only.
- HomeKit does not provide a clean way to expose fan speed/mode *inside* a thermostat tile. If you expose the fan entity, it will show up as a separate HomeKit accessory/tile.

## Disclaimer

See `DISCLAIMER.md`.

## Limitations

- Not affiliated with Quilt; no official support.
- Some advanced HVAC features may not map perfectly to HA/HomeKit UX (for example, fan speed/mode).
- This project was vibe coded with OpenAI Codex. Please treat it as an unofficial community integration and verify behavior in your environment before relying on it for critical automations.

## Development

- Run the complete local verification gate before publishing:
  - `mise run ci`
  - This runs unit tests, the coverage check, real Home Assistant 2026.3/2026.10/2026.11 checks, and Hassfest.
  - The runtime checks cover Celsius/Fahrenheit readings, setpoints, heat/cool ranges, and outgoing requests. They do not contact Quilt or control devices.
- Run unit tests + coverage:
  - `uv --directory . run --with-requirements requirements-dev.txt coverage run -m pytest -W error`
  - `uv --directory . run --with-requirements requirements-dev.txt coverage report --fail-under=86`
- Check the real minimum Home Assistant API contracts:
  - `uv --directory . run --isolated --python 3.14 --with homeassistant==2026.3.0 --with grpcio==1.78.0 python -m scripts.smoke_ha_2026_3`
  - This is a narrow API smoke for the real Home Assistant 2026.3.0 floor, not a full Home Assistant runtime test.
- Check the Home Assistant 2026.10 runtime and its `grpcio==1.83.1` dependency:
  - `uv --directory . run --isolated --python 3.14 --exclude-newer-package homeassistant=2026-10-08T00:00:00Z --with homeassistant==2026.10.0 --with grpcio==1.83.1 python -m scripts.smoke_ha_2026_10`
  - The Quilt component encodes protobuf messages directly; it has no generated gRPC stubs that impose a separate generator-version floor.
- Check climate behavior with Home Assistant 2026.11:
  - `uv --directory . run --isolated --python 3.14 --exclude-newer-package homeassistant=2026-11-05T00:00:00Z --with homeassistant==2026.11.0 --with grpcio==1.83.1 python -m scripts.smoke_climate`
  - This also fails if Quilt logs deprecated climate API warnings.

## Issues

- Use GitHub Issues for bug reports and feature requests.
- Please include logs, exact repro steps, and your Home Assistant version when reporting bugs.

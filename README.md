[![marketplace_badge](https://img.shields.io/badge/Marketplace-Default-orange.svg?style=for-the-badge&logo=homeassistant&cacheSeconds=3600)](https://www.home-assistant.io/integrations/marketplace/) [![size_badge](https://img.shields.io/github/repo-size/gjohansson-ST/weather_helper?style=for-the-badge&cacheSeconds=3600)](https://github.com/gjohansson-ST/weather_helper) [![version_badge](https://img.shields.io/github/v/release/gjohansson-ST/weather_helper?label=Latest%20release&style=for-the-badge&cacheSeconds=3600)](https://github.com/gjohansson-ST/weather_helper/releases/latest) [![download_badge](https://img.shields.io/github/downloads/gjohansson-ST/weather_helper/total?style=for-the-badge&cacheSeconds=3600)](https://github.com/gjohansson-ST/weather_helper/releases/latest) ![GitHub Repo stars](https://img.shields.io/github/stars/gjohansson-ST/weather_helper?style=for-the-badge&cacheSeconds=3600) ![GitHub Issues or Pull Requests](https://img.shields.io/github/issues/gjohansson-ST/weather_helper?style=for-the-badge&cacheSeconds=3600) ![GitHub License](https://img.shields.io/github/license/gjohansson-ST/weather_helper?style=for-the-badge&cacheSeconds=3600) [![Made for Home Assistant](https://img.shields.io/badge/Made_for-Home%20Assistant-blue?style=for-the-badge&logo=homeassistant)](https://github.com/home-assistant) [![Discord](https://img.shields.io/discord/872446427664625664?style=for-the-badge&label=Discord&cacheSeconds=3600)](https://discord.gg/EG7cWFQMGW)

[![GitHub Sponsors](https://img.shields.io/badge/GitHub_Sponsors-Sponsor_me-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white)](https://github.com/sponsors/gjohansson-ST) [![Ko-fi](https://img.shields.io/badge/Ko--fi-Support_me-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/gjohansson) [![Buy Me a Coffee](https://img.shields.io/badge/Buy_Me_a_Coffee-Support_me-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/gjohansson)

# Home Assistant weather forecasts as sensors

---

**Title:** "Weather forecast helper"

**Description:** "Create sensors from the forecasts of any weather entity."

**Version:** 0.0.0 (not yet released)

**Date created:** 2026-12-14

**Last update:** 2026-12-14

---

Weather entities in Home Assistant no longer keep their forecast in an attribute; it is only available
through the `weather.get_forecasts` action. This integration calls that action for you on a schedule and
turns the result into sensors, so forecasts can be used directly in dashboards, automations and templates.

It works with any weather entity, from any integration, and uses the forecast types that entity supports:
daily, hourly and/or twice daily.

## What you get

For each forecast type the weather entity supports, one sensor is created per forecast value that the
weather entity provides. The sensors are named after the forecast type and value, for example
`Hourly forecast temperature` or `Daily forecast precipitation`.

| Sensor                      | Enabled by default | State                          | Attributes                                                                                                         |
| --------------------------- | ------------------ | ------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| `<type> forecast condition` | Yes                | Condition of the next forecast | `datetime`: time of the next forecast<br>`forecast`: the complete forecast, as returned by `weather.get_forecasts` |
| `<type> forecast <value>`   | No                 | Value of the next forecast     | `datetime`: time of the next forecast<br>`forecast`: all upcoming entries as a list of `{datetime, <value>}`       |

Supported values:

- Condition
- Temperature, low temperature, apparent temperature and dew point
- Humidity
- Precipitation and precipitation probability
- Pressure
- Wind speed, wind gust speed and wind bearing
- Cloud coverage
- UV index

Sensors are only created for values the weather entity actually provides. Other values the weather entity
returns are not given their own sensor, but are still included in the full forecast on the condition sensor.

Good to know:

- The sensors are linked to the device of the selected weather entity, so they show up on that device's page.
- Units follow the weather entity (for example °C or °F, km/h or m/s).
- Only the condition sensors are enabled by default. Enable the other sensors you need from the entity settings.
- Attributes of these sensors are never stored by the recorder, as forecasts are large and change on every update.
- If fetching one forecast type fails, only the sensors of that forecast type become unavailable.

### Example

Use the full hourly forecast in a template:

```jinja
{% set forecast = state_attr('sensor.home_hourly_forecast_condition', 'forecast') %}
{{ forecast[:6] | map(attribute='temperature') | max }}
```

Or the next six hourly temperatures from the temperature sensor:

```jinja
{{ state_attr('sensor.home_hourly_forecast_temperature', 'forecast')[:6]
   | map(attribute='temperature') | list }}
```

## Configuration Options

### Set once

- Weather entity: The weather entity to fetch forecasts from. Each weather entity can only be added once.

### Options that you can change at any time

- Update interval: How often the forecasts are fetched, in minutes (default 30, minimum 5). Don't set it lower
  than how often your weather integration updates.

<!-- ha-marketplace:exclude-start -->

## Installation

### Option 1 (preferred)

Install from the [Marketplace](https://www.home-assistant.io/integrations/marketplace/) in Home Assistant:

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=gjohansson-ST&repository=weather_helper&category=integration)

Or add it from **Settings** > **Marketplace** > **Add from link** with `gjohansson-ST/weather_helper`.

### Option 2

1. Below config-folder create a new folder called `custom_components` if not already exist.
2. Below new `custom_components` folder create a new folder called `weather_helper`
3. Upload the files/folders in `custom_components/weather_helper` directory to the newly created folder.
4. Restart before proceeding

<!-- ha-marketplace:exclude-end -->

## Activate integration in HA

[![Add integrations](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=weather_helper)

After installation go to "Devices & services" in HA, press "+ Add integration" and find "Weather forecast helper"
Select the weather entity to create forecast sensors for
No restart needed

To change the update interval, press the cogwheel on the entry on the integration page.

## Contributions are more than welcome

If not for code, maybe add a language file for your language.
Use `translations/en.json` provided by the integration as a template for adding another language.

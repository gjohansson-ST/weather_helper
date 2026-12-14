# Weather forecast helper

A Home Assistant helper that turns the forecasts of any weather entity into sensors.

The helper periodically calls `weather.get_forecasts` on the selected weather entity for every
forecast type it supports (daily, hourly, twice daily) and creates sensor entities from the result.
The sensors are linked to the device of the source weather entity, like other helpers.

## Entities

For each forecast type the source supports, one sensor is created per forecast value the source
provides, for example `Hourly forecast temperature` or `Daily forecast precipitation`.

- **State**: the value of the next forecast entry.
- **`datetime` attribute**: the time of that entry.
- **`forecast` attribute**: all upcoming entries as a list of `{datetime, <value>}`.

The condition sensor (`Hourly forecast condition`, `Daily forecast condition`, ...) instead holds the
complete forecast in its `forecast` attribute. Only the condition sensors are enabled by default; all
others are created disabled and can be enabled as needed.

Supported values: condition, temperature, low temperature, apparent temperature, dew point,
humidity, precipitation, precipitation probability, pressure, wind speed, wind gust speed,
wind bearing, cloud coverage and UV index. Other values are ignored, except in the full forecast.

Attributes of these sensors are never recorded by the recorder, as forecasts are large and change
constantly.

## Configuration

Add the helper from **Settings → Devices & services → Helpers → Create helper → Weather forecast
helper**, select a weather entity and an update interval (default 30 minutes). The update interval
can later be changed from the helper's options.

"""Coordinator fetching forecasts from the source weather entity."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.weather import (
    DOMAIN as WEATHER_DOMAIN,
)
from homeassistant.components.weather import (
    SERVICE_GET_FORECASTS,
    WeatherEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_SUPPORTED_FEATURES, CONF_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ATTR_FORECAST,
    CONF_UPDATE_INTERVAL,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    FORECAST_DAILY,
    FORECAST_HOURLY,
    FORECAST_TWICE_DAILY,
    LOGGER,
)

type WeatherHelperConfigEntry = ConfigEntry[WeatherHelperCoordinator]
type ForecastData = dict[str, list[dict[str, Any]]]

FORECAST_TYPE_FEATURE: dict[str, WeatherEntityFeature] = {
    FORECAST_DAILY: WeatherEntityFeature.FORECAST_DAILY,
    FORECAST_HOURLY: WeatherEntityFeature.FORECAST_HOURLY,
    FORECAST_TWICE_DAILY: WeatherEntityFeature.FORECAST_TWICE_DAILY,
}


class WeatherHelperCoordinator(DataUpdateCoordinator[ForecastData]):
    """Fetch all supported forecast types from a weather entity."""

    config_entry: WeatherHelperConfigEntry

    def __init__(self, hass: HomeAssistant, entry: WeatherHelperConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                minutes=entry.options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
            ),
        )
        self.source_entity_id: str = entry.options[CONF_ENTITY_ID]

    def supported_forecast_types(self) -> list[str]:
        """Return the forecast types the source entity currently supports."""
        if (state := self.hass.states.get(self.source_entity_id)) is None:
            return []
        features = int(state.attributes.get(ATTR_SUPPORTED_FEATURES) or 0)
        return [
            forecast_type
            for forecast_type, feature in FORECAST_TYPE_FEATURE.items()
            if features & feature
        ]

    async def _async_update_data(self) -> ForecastData:
        """Call weather.get_forecasts for each supported forecast type."""
        if self.hass.states.get(self.source_entity_id) is None:
            raise UpdateFailed(
                f"Source entity {self.source_entity_id} is not available"
            )

        forecast_types = self.supported_forecast_types()
        data: ForecastData = {}
        errors: dict[str, HomeAssistantError] = {}
        for forecast_type in forecast_types:
            try:
                response = await self.hass.services.async_call(
                    WEATHER_DOMAIN,
                    SERVICE_GET_FORECASTS,
                    {CONF_ENTITY_ID: self.source_entity_id, "type": forecast_type},
                    blocking=True,
                    return_response=True,
                )
            except HomeAssistantError as err:
                # Leave the type out of the data so its entities go unavailable
                LOGGER.debug(
                    "Could not fetch %s forecast from %s: %s",
                    forecast_type,
                    self.source_entity_id,
                    err,
                )
                errors[forecast_type] = err
                continue
            entity_response: dict[str, Any] = (response or {}).get(
                self.source_entity_id, {}
            )
            data[forecast_type] = list(entity_response.get(ATTR_FORECAST) or [])

        if forecast_types and len(errors) == len(forecast_types):
            raise UpdateFailed(
                f"Could not fetch any forecast from {self.source_entity_id}: "
                + "; ".join(f"{type_}: {err}" for type_, err in errors.items())
            )
        return data

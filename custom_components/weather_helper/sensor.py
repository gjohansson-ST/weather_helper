"""Sensor platform for the Weather forecast helper integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.components.weather import (
    ATTR_CONDITION_CLEAR_NIGHT,
    ATTR_CONDITION_CLOUDY,
    ATTR_CONDITION_EXCEPTIONAL,
    ATTR_CONDITION_FOG,
    ATTR_CONDITION_HAIL,
    ATTR_CONDITION_LIGHTNING,
    ATTR_CONDITION_LIGHTNING_RAINY,
    ATTR_CONDITION_PARTLYCLOUDY,
    ATTR_CONDITION_POURING,
    ATTR_CONDITION_RAINY,
    ATTR_CONDITION_SNOWY,
    ATTR_CONDITION_SNOWY_RAINY,
    ATTR_CONDITION_SUNNY,
    ATTR_CONDITION_WINDY,
    ATTR_CONDITION_WINDY_VARIANT,
    ATTR_FORECAST_APPARENT_TEMP,
    ATTR_FORECAST_CLOUD_COVERAGE,
    ATTR_FORECAST_CONDITION,
    ATTR_FORECAST_DEW_POINT,
    ATTR_FORECAST_HUMIDITY,
    ATTR_FORECAST_PRECIPITATION,
    ATTR_FORECAST_PRECIPITATION_PROBABILITY,
    ATTR_FORECAST_PRESSURE,
    ATTR_FORECAST_TEMP,
    ATTR_FORECAST_TEMP_LOW,
    ATTR_FORECAST_UV_INDEX,
    ATTR_FORECAST_WIND_BEARING,
    ATTR_FORECAST_WIND_GUST_SPEED,
    ATTR_FORECAST_WIND_SPEED,
    ATTR_WEATHER_PRECIPITATION_UNIT,
    ATTR_WEATHER_PRESSURE_UNIT,
    ATTR_WEATHER_TEMPERATURE_UNIT,
    ATTR_WEATHER_WIND_SPEED_UNIT,
)
from homeassistant.const import DEGREE, MATCH_ALL, PERCENTAGE, UV_INDEX
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device import async_entity_id_to_device
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTR_FORECAST, ATTR_FORECAST_TIME, FORECAST_TWICE_DAILY
from .coordinator import WeatherHelperConfigEntry, WeatherHelperCoordinator

CONDITIONS = [
    ATTR_CONDITION_CLEAR_NIGHT,
    ATTR_CONDITION_CLOUDY,
    ATTR_CONDITION_EXCEPTIONAL,
    ATTR_CONDITION_FOG,
    ATTR_CONDITION_HAIL,
    ATTR_CONDITION_LIGHTNING,
    ATTR_CONDITION_LIGHTNING_RAINY,
    ATTR_CONDITION_PARTLYCLOUDY,
    ATTR_CONDITION_POURING,
    ATTR_CONDITION_RAINY,
    ATTR_CONDITION_SNOWY,
    ATTR_CONDITION_SNOWY_RAINY,
    ATTR_CONDITION_SUNNY,
    ATTR_CONDITION_WINDY,
    ATTR_CONDITION_WINDY_VARIANT,
]

FORECAST_TYPE_NAME = {
    "daily": "Daily",
    "hourly": "Hourly",
    FORECAST_TWICE_DAILY: "Twice daily",
}


@dataclass(frozen=True, kw_only=True)
class WeatherHelperSensorEntityDescription(SensorEntityDescription):
    """Describe a forecast sensor."""

    # Attribute on the source weather entity holding the unit used in the forecast
    unit_attribute: str | None = None


SENSOR_TYPES: tuple[WeatherHelperSensorEntityDescription, ...] = (
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_CONDITION,
        translation_key="condition",
        device_class=SensorDeviceClass.ENUM,
        options=CONDITIONS,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_TEMP,
        translation_key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        unit_attribute=ATTR_WEATHER_TEMPERATURE_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_TEMP_LOW,
        translation_key="templow",
        device_class=SensorDeviceClass.TEMPERATURE,
        unit_attribute=ATTR_WEATHER_TEMPERATURE_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_APPARENT_TEMP,
        translation_key="apparent_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        unit_attribute=ATTR_WEATHER_TEMPERATURE_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_DEW_POINT,
        translation_key="dew_point",
        device_class=SensorDeviceClass.TEMPERATURE,
        unit_attribute=ATTR_WEATHER_TEMPERATURE_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_HUMIDITY,
        translation_key="humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_PRECIPITATION,
        translation_key="precipitation",
        device_class=SensorDeviceClass.PRECIPITATION,
        unit_attribute=ATTR_WEATHER_PRECIPITATION_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_PRECIPITATION_PROBABILITY,
        translation_key="precipitation_probability",
        native_unit_of_measurement=PERCENTAGE,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_PRESSURE,
        translation_key="pressure",
        device_class=SensorDeviceClass.PRESSURE,
        unit_attribute=ATTR_WEATHER_PRESSURE_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_WIND_SPEED,
        translation_key="wind_speed",
        device_class=SensorDeviceClass.WIND_SPEED,
        unit_attribute=ATTR_WEATHER_WIND_SPEED_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_WIND_GUST_SPEED,
        translation_key="wind_gust_speed",
        device_class=SensorDeviceClass.WIND_SPEED,
        unit_attribute=ATTR_WEATHER_WIND_SPEED_UNIT,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_WIND_BEARING,
        translation_key="wind_bearing",
        device_class=SensorDeviceClass.WIND_DIRECTION,
        native_unit_of_measurement=DEGREE,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_CLOUD_COVERAGE,
        translation_key="cloud_coverage",
        native_unit_of_measurement=PERCENTAGE,
    ),
    WeatherHelperSensorEntityDescription(
        key=ATTR_FORECAST_UV_INDEX,
        translation_key="uv_index",
        native_unit_of_measurement=UV_INDEX,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WeatherHelperConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up forecast sensors from a config entry."""
    coordinator = entry.runtime_data
    added: set[tuple[str, str]] = set()

    @callback
    def _async_add_new_entities() -> None:
        """Add sensors for forecast data not seen before.

        Forecast types that failed to fetch are missing from the data, so their
        sensors are added once a later fetch succeeds.
        """
        entities: list[WeatherHelperSensor] = []
        for forecast_type, forecast in (coordinator.data or {}).items():
            # Only create sensors for the kinds the source actually provides
            provided_keys = {key for item in forecast for key in item}
            for description in SENSOR_TYPES:
                if (forecast_type, description.key) in added or (
                    description.key not in provided_keys
                    # Always create the condition sensor as it has the full forecast
                    and description.key != ATTR_FORECAST_CONDITION
                ):
                    continue
                added.add((forecast_type, description.key))
                entities.append(
                    WeatherHelperSensor(coordinator, forecast_type, description)
                )
        if entities:
            async_add_entities(entities)

    _async_add_new_entities()
    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_entities))


class WeatherHelperSensor(CoordinatorEntity[WeatherHelperCoordinator], SensorEntity):
    """Sensor exposing the next value of one kind of forecast data."""

    entity_description: WeatherHelperSensorEntityDescription
    _attr_has_entity_name = True
    # Forecast lists are large and change constantly, never record attributes
    _unrecorded_attributes = frozenset({MATCH_ALL})

    def __init__(
        self,
        coordinator: WeatherHelperCoordinator,
        forecast_type: str,
        description: WeatherHelperSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._forecast_type = forecast_type
        self._is_main = description.key == ATTR_FORECAST_CONDITION
        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_{forecast_type}_{description.key}"
        )
        self._attr_translation_placeholders = {
            "forecast_type": FORECAST_TYPE_NAME[forecast_type]
        }
        self._attr_entity_registry_enabled_default = self._is_main
        # Link to the device of the source weather entity, like other helpers
        self.device_entry = async_entity_id_to_device(
            coordinator.hass, coordinator.source_entity_id
        )
        self._update_from_data()

    @property
    def _forecast(self) -> list[dict[str, Any]]:
        """Return the forecast list for this sensor's forecast type."""
        return (self.coordinator.data or {}).get(self._forecast_type) or []

    @callback
    def _update_from_data(self) -> None:
        """Update state and attributes from coordinator data."""
        forecast = self._forecast
        key = self.entity_description.key

        if self.entity_description.unit_attribute and (
            source := self.coordinator.hass.states.get(
                self.coordinator.source_entity_id
            )
        ):
            self._attr_native_unit_of_measurement = source.attributes.get(
                self.entity_description.unit_attribute
            )

        value = forecast[0].get(key) if forecast else None
        if self._is_main:
            if value not in CONDITIONS:
                value = None
        elif isinstance(value, bool) or not isinstance(value, (int, float)):
            # Some providers use non-numeric values (e.g. wind bearing "N")
            value = None
        self._attr_native_value = value

        attributes: dict[str, Any] = {
            ATTR_FORECAST_TIME: forecast[0].get(ATTR_FORECAST_TIME)
            if forecast
            else None,
        }
        if self._is_main:
            attributes[ATTR_FORECAST] = forecast
        else:
            attributes[ATTR_FORECAST] = [
                {ATTR_FORECAST_TIME: item.get(ATTR_FORECAST_TIME), key: item.get(key)}
                for item in forecast
                if key in item
            ]
        self._attr_extra_state_attributes = attributes

    @property
    def available(self) -> bool:
        """Return if the forecast type is still provided by the source."""
        return super().available and self._forecast_type in (
            self.coordinator.data or {}
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self._update_from_data()
        super()._handle_coordinator_update()

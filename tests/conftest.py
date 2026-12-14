"""Fixtures for Weather forecast helper tests."""

from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Any

import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    MockModule,
    MockPlatform,
    mock_config_flow,
    mock_integration,
    mock_platform,
)

from custom_components.weather_helper.const import DOMAIN
from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow
from homeassistant.const import (
    Platform,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

SOURCE_ENTITY_ID = "weather.home"
TEST_DOMAIN = "test"

DAILY_FORECAST: list[Forecast] = [
    Forecast(
        datetime=f"2026-12-{day}T12:00:00+00:00",
        condition="rainy",
        native_temperature=10.0 + offset,
        native_templow=2.0,
        native_precipitation=1.5,
        precipitation_probability=80,
    )
    for offset, day in enumerate(range(14, 19))
]

HOURLY_FORECAST: list[Forecast] = [
    Forecast(
        datetime=f"2026-12-14T{hour:02d}:00:00+00:00",
        condition="cloudy",
        native_temperature=12.0 + hour,
        native_wind_speed=3.0,
        wind_bearing=180,
        humidity=70,
        uv_index=2,
    )
    for hour in range(12)
]


@dataclass
class MockWeatherData:
    """Data the mock weather entity returns, changeable from tests."""

    daily: list[Forecast] = field(default_factory=lambda: list(DAILY_FORECAST))
    hourly: list[Forecast] = field(default_factory=lambda: list(HOURLY_FORECAST))
    failing: set[str] = field(default_factory=set)
    supported_features: WeatherEntityFeature = (
        WeatherEntityFeature.FORECAST_DAILY | WeatherEntityFeature.FORECAST_HOURLY
    )


class MockWeather(WeatherEntity):
    """Weather entity returning forecasts from MockWeatherData."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_unique_id = "home"
    _attr_condition = "sunny"
    _attr_native_temperature = 20.0
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS
    _attr_device_info = DeviceInfo(identifiers={(TEST_DOMAIN, "home")}, name="Home")

    def __init__(self, data: MockWeatherData) -> None:
        """Initialize the entity."""
        self._data = data
        self._attr_supported_features = data.supported_features

    def _forecast(self, forecast_type: str) -> list[Forecast]:
        if forecast_type in self._data.failing:
            raise HomeAssistantError(f"{forecast_type} failed")
        return getattr(self._data, forecast_type)

    async def async_forecast_daily(self) -> list[Forecast]:
        """Return the daily forecast."""
        return self._forecast("daily")

    async def async_forecast_hourly(self) -> list[Forecast]:
        """Return the hourly forecast."""
        return self._forecast("hourly")


@pytest.fixture
def weather_data() -> MockWeatherData:
    """Return the data of the mock weather entity."""
    return MockWeatherData()


class MockFlow(ConfigFlow):
    """Config flow of the mock weather integration."""


@pytest.fixture
async def weather_entry(
    hass: HomeAssistant, weather_data: MockWeatherData
) -> AsyncGenerator[MockConfigEntry]:
    """Set up a mock integration providing a weather entity on a device."""

    async def async_setup_entry_init(hass: HomeAssistant, entry: ConfigEntry) -> None:
        await hass.config_entries.async_forward_entry_setups(entry, [Platform.WEATHER])

    async def async_setup_entry_weather(
        hass: HomeAssistant,
        entry: ConfigEntry,
        async_add_entities: AddConfigEntryEntitiesCallback,
    ) -> None:
        async_add_entities([MockWeather(weather_data)])

    mock_integration(
        hass, MockModule(TEST_DOMAIN, async_setup_entry=async_setup_entry_init)
    )
    mock_platform(hass, f"{TEST_DOMAIN}.config_flow")
    mock_platform(
        hass,
        f"{TEST_DOMAIN}.{Platform.WEATHER}",
        MockPlatform(async_setup_entry=async_setup_entry_weather),
    )
    entry = MockConfigEntry(domain=TEST_DOMAIN)
    entry.add_to_hass(hass)
    with mock_config_flow(TEST_DOMAIN, MockFlow):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert hass.states.get(SOURCE_ENTITY_ID)
        yield entry


@pytest.fixture
def options() -> dict[str, Any]:
    """Return the options of the config entry."""
    return {"entity_id": SOURCE_ENTITY_ID}


@pytest.fixture
def config_entry(options: dict[str, Any]) -> MockConfigEntry:
    """Return a config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        entry_id="01KCFORECASTHELPERENTRY01",
        title="Home forecast",
        options=options,
        version=1,
        minor_version=1,
    )


@pytest.fixture
async def loaded_entry(
    hass: HomeAssistant, weather_entry: MockConfigEntry, config_entry: MockConfigEntry
) -> AsyncGenerator[MockConfigEntry]:
    """Set up the integration for the mock weather entity."""
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    yield config_entry

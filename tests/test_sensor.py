"""Tests for the Weather forecast helper sensors."""

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.components.recorder.common import async_wait_recording_done
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.history import get_significant_states
from homeassistant.components.weather import Forecast
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from .conftest import HOURLY_FORECAST, SOURCE_ENTITY_ID, TEST_DOMAIN, MockWeatherData

DAILY_CONDITION = "sensor.home_daily_forecast_condition"
HOURLY_CONDITION = "sensor.home_hourly_forecast_condition"
HOURLY_TEMPERATURE = "sensor.home_hourly_forecast_temperature"


async def _enable_all(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Enable all sensors of the entry and reload it."""
    entity_registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(entity_registry, entry.entry_id):
        entity_registry.async_update_entity(entity.entity_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def _refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Move time past the update interval so the forecasts are fetched again."""
    freezer.tick(timedelta(minutes=30))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_entities(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    loaded_entry: MockConfigEntry,
) -> None:
    """Test sensors are created per provided value and only conditions are enabled."""
    entities = {
        entity.entity_id: entity
        for entity in er.async_entries_for_config_entry(
            entity_registry, loaded_entry.entry_id
        )
    }
    assert set(entities) == {
        "sensor.home_daily_forecast_condition",
        "sensor.home_daily_forecast_temperature",
        "sensor.home_daily_forecast_low_temperature",
        "sensor.home_daily_forecast_precipitation",
        "sensor.home_daily_forecast_precipitation_probability",
        "sensor.home_hourly_forecast_condition",
        "sensor.home_hourly_forecast_temperature",
        "sensor.home_hourly_forecast_humidity",
        "sensor.home_hourly_forecast_wind_speed",
        "sensor.home_hourly_forecast_wind_bearing",
        "sensor.home_hourly_forecast_uv_index",
    }
    enabled = {
        entity_id for entity_id, entity in entities.items() if not entity.disabled
    }
    assert enabled == {DAILY_CONDITION, HOURLY_CONDITION}
    assert entities[HOURLY_TEMPERATURE].unique_id == (
        f"{loaded_entry.entry_id}_hourly_temperature"
    )


async def test_linked_to_source_device(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    loaded_entry: MockConfigEntry,
) -> None:
    """Test sensors are linked to the device of the weather entity."""
    weather = entity_registry.async_get(SOURCE_ENTITY_ID)
    assert weather.device_id
    device = device_registry.async_get(weather.device_id)
    assert device.identifiers == {(TEST_DOMAIN, "home")}
    for entity in er.async_entries_for_config_entry(
        entity_registry, loaded_entry.entry_id
    ):
        assert entity.device_id == device.id
    # The entry is not added to the device of the weather entity
    assert device.config_entry_id != loaded_entry.entry_id


async def test_condition_sensor(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    """Test the condition sensor holds the next condition and the full forecast."""
    state = hass.states.get(HOURLY_CONDITION)
    assert state.state == "cloudy"
    assert state.attributes["friendly_name"] == "Home Hourly forecast condition"
    assert state.attributes["device_class"] == "enum"
    assert state.attributes["datetime"] == "2026-12-14T00:00:00+00:00"
    forecast = state.attributes["forecast"]
    assert len(forecast) == len(HOURLY_FORECAST)
    assert forecast[1] == {
        "datetime": "2026-12-14T01:00:00+00:00",
        "condition": "cloudy",
        "temperature": 13.0,
        "wind_speed": 10.8,
        "wind_bearing": 180,
        "humidity": 70,
        "uv_index": 2,
    }

    assert hass.states.get(DAILY_CONDITION).state == "rainy"


async def test_value_sensors(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    """Test value sensors hold the next value, the unit and the upcoming values."""
    await _enable_all(hass, loaded_entry)

    state = hass.states.get(HOURLY_TEMPERATURE)
    assert state.state == "12.0"
    assert state.attributes["unit_of_measurement"] == "°C"
    assert state.attributes["device_class"] == "temperature"
    assert "state_class" not in state.attributes
    assert state.attributes["datetime"] == "2026-12-14T00:00:00+00:00"
    assert state.attributes["forecast"][:2] == [
        {"datetime": "2026-12-14T00:00:00+00:00", "temperature": 12.0},
        {"datetime": "2026-12-14T01:00:00+00:00", "temperature": 13.0},
    ]

    expected = {
        "sensor.home_hourly_forecast_wind_speed": ("10.8", "km/h"),
        "sensor.home_hourly_forecast_wind_bearing": ("180", "°"),
        "sensor.home_hourly_forecast_humidity": ("70", "%"),
        "sensor.home_hourly_forecast_uv_index": ("2", "UV index"),
        "sensor.home_daily_forecast_temperature": ("10.0", "°C"),
        "sensor.home_daily_forecast_low_temperature": ("2.0", "°C"),
        "sensor.home_daily_forecast_precipitation": ("1.5", "mm"),
        "sensor.home_daily_forecast_precipitation_probability": ("80", "%"),
    }
    for entity_id, (value, unit) in expected.items():
        state = hass.states.get(entity_id)
        assert (state.state, state.attributes["unit_of_measurement"]) == (
            value,
            unit,
        ), entity_id


async def test_invalid_values(
    freezer: FrozenDateTimeFactory,
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    weather_data: MockWeatherData,
) -> None:
    """Test unknown conditions and non-numeric values give an unknown state."""
    await _enable_all(hass, loaded_entry)
    weather_data.hourly = [
        Forecast(
            datetime="2026-12-14T00:00:00+00:00",
            condition="not-a-condition",
            native_temperature=12.0,
            wind_bearing="N",
        )
    ]
    await _refresh(hass, freezer)

    assert hass.states.get(HOURLY_CONDITION).state == STATE_UNKNOWN
    assert hass.states.get("sensor.home_hourly_forecast_wind_bearing").state == (
        STATE_UNKNOWN
    )
    assert hass.states.get(HOURLY_TEMPERATURE).state == "12.0"


async def test_empty_forecast(
    freezer: FrozenDateTimeFactory,
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    weather_data: MockWeatherData,
) -> None:
    """Test an empty forecast gives an unknown state."""
    weather_data.hourly = []
    await _refresh(hass, freezer)

    state = hass.states.get(HOURLY_CONDITION)
    assert state.state == STATE_UNKNOWN
    assert state.attributes["datetime"] is None
    assert state.attributes["forecast"] == []


async def test_update_interval(
    freezer: FrozenDateTimeFactory,
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    weather_data: MockWeatherData,
) -> None:
    """Test forecasts are fetched again after the update interval."""
    weather_data.hourly = [
        Forecast(datetime="2026-12-14T01:00:00+00:00", condition="sunny")
    ]

    freezer.tick(timedelta(minutes=29))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(HOURLY_CONDITION).state == "cloudy"

    freezer.tick(timedelta(minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(HOURLY_CONDITION).state == "sunny"


async def test_partial_failure(
    freezer: FrozenDateTimeFactory,
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    weather_data: MockWeatherData,
) -> None:
    """Test only the sensors of a failing forecast type go unavailable."""
    weather_data.failing = {"daily"}
    await _refresh(hass, freezer)

    assert hass.states.get(DAILY_CONDITION).state == STATE_UNAVAILABLE
    assert hass.states.get(HOURLY_CONDITION).state == "cloudy"

    weather_data.failing = {"daily", "hourly"}
    await _refresh(hass, freezer)

    assert hass.states.get(DAILY_CONDITION).state == STATE_UNAVAILABLE
    assert hass.states.get(HOURLY_CONDITION).state == STATE_UNAVAILABLE

    weather_data.failing = set()
    await _refresh(hass, freezer)

    assert hass.states.get(DAILY_CONDITION).state == "rainy"
    assert hass.states.get(HOURLY_CONDITION).state == "cloudy"


async def test_failing_at_setup_added_later(
    freezer: FrozenDateTimeFactory,
    hass: HomeAssistant,
    weather_entry: MockConfigEntry,
    weather_data: MockWeatherData,
    config_entry: MockConfigEntry,
) -> None:
    """Test sensors of a forecast type failing at setup are added once it works."""
    weather_data.failing = {"hourly"}
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(DAILY_CONDITION).state == "rainy"
    assert hass.states.get(HOURLY_CONDITION) is None

    weather_data.failing = set()
    await _refresh(hass, freezer)

    assert hass.states.get(HOURLY_CONDITION).state == "cloudy"


async def test_attributes_not_recorded(
    recorder_mock: Recorder, hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    """Test the forecast attributes are excluded from the recorder."""
    await _enable_all(hass, loaded_entry)
    await async_wait_recording_done(hass)

    states = await hass.async_add_executor_job(
        get_significant_states,
        hass,
        dt_util.utcnow() - timedelta(hours=1),
        None,
        [HOURLY_CONDITION, HOURLY_TEMPERATURE],
    )
    for entity_id in (HOURLY_CONDITION, HOURLY_TEMPERATURE):
        assert states[entity_id]
        for state in states[entity_id]:
            assert "forecast" not in state.attributes
            assert "datetime" not in state.attributes
            assert "friendly_name" in state.attributes


async def test_unload(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """Test unloading the entry makes the sensors unavailable."""
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(HOURLY_CONDITION).state == STATE_UNAVAILABLE


async def test_snapshot(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    weather_entry: MockConfigEntry,
    weather_data: MockWeatherData,
    config_entry: MockConfigEntry,
    snapshot: SnapshotAssertion,
) -> None:
    """Snapshot the entities created from a short forecast with all values."""
    weather_data.daily = [
        Forecast(
            datetime=f"2026-12-{day}T12:00:00+00:00",
            condition=condition,
            native_temperature=temperature,
            native_templow=temperature - 6,
            native_precipitation=precipitation,
            precipitation_probability=probability,
        )
        for day, condition, temperature, precipitation, probability in (
            (14, "rainy", 8.0, 4.2, 90),
            (15, "partlycloudy", 6.5, 0.0, 10),
        )
    ]
    weather_data.hourly = [
        Forecast(
            datetime=f"2026-12-14T{hour:02d}:00:00+00:00",
            condition=condition,
            native_temperature=temperature,
            native_apparent_temperature=temperature - 2,
            native_dew_point=temperature - 4,
            humidity=humidity,
            native_pressure=1012.0,
            native_wind_speed=4.0,
            native_wind_gust_speed=7.0,
            wind_bearing=225,
            cloud_coverage=cloud_coverage,
            uv_index=1,
        )
        for hour, condition, temperature, humidity, cloud_coverage in (
            (12, "cloudy", 7.0, 80, 90),
            (13, "rainy", 6.0, 92, 100),
        )
    ]
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    # Registry entries show which sensors are enabled by default
    entity_entries = sorted(
        er.async_entries_for_config_entry(entity_registry, config_entry.entry_id),
        key=lambda entry: entry.entity_id,
    )
    for entity_entry in entity_entries:
        assert entity_entry == snapshot(name=f"{entity_entry.entity_id}-entry")

    await _enable_all(hass, config_entry)
    for entity_entry in entity_entries:
        state = hass.states.get(entity_entry.entity_id)
        assert state, entity_entry.entity_id
        assert state == snapshot(name=f"{entity_entry.entity_id}-state")

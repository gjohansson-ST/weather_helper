"""Tests for the Weather forecast helper setup."""

from pytest_homeassistant.common import MockConfigEntry

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SOURCE_ENTITY_ID, MockWeatherData


async def test_setup_and_unload(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    """Test setting up and unloading the entry."""
    assert loaded_entry.state is ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    await hass.async_block_till_done()

    assert loaded_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retry_without_source(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """Test setup is retried when the weather entity doesn't exist yet."""
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_retry_all_forecasts_failing(
    hass: HomeAssistant,
    weather_entry: MockConfigEntry,
    weather_data: MockWeatherData,
    config_entry: MockConfigEntry,
) -> None:
    """Test setup is retried when every forecast type fails."""
    weather_data.failing = {"daily", "hourly"}
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_source_entity_id_changed(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    loaded_entry: MockConfigEntry,
) -> None:
    """Test the entry follows the weather entity when its entity ID changes."""
    entity_registry.async_update_entity(
        SOURCE_ENTITY_ID, new_entity_id="weather.new_home"
    )
    await hass.async_block_till_done()

    assert loaded_entry.options["entity_id"] == "weather.new_home"
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.home_daily_forecast_condition").state == "rainy"

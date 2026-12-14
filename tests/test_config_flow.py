"""Tests for the Weather forecast helper config flow."""

from datetime import timedelta

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.weather_helper.const import DOMAIN
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

from .conftest import SOURCE_ENTITY_ID


@pytest.mark.usefixtures("weather_entry")
async def test_user_flow(hass: HomeAssistant) -> None:
    """Test creating an entry only asks for the weather entity."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert list(result["data_schema"].schema) == ["entity_id"]

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"entity_id": SOURCE_ENTITY_ID}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Home forecast"
    assert result["options"] == {"entity_id": SOURCE_ENTITY_ID}

    entry = result["result"]
    assert entry.runtime_data.update_interval == timedelta(minutes=30)


@pytest.mark.usefixtures("loaded_entry")
async def test_user_flow_already_configured(hass: HomeAssistant) -> None:
    """Test a weather entity can only be added once."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"entity_id": SOURCE_ENTITY_ID}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user_flow_title_without_state(hass: HomeAssistant) -> None:
    """Test the title falls back to the entity ID when the entity has no state."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"entity_id": "weather.missing"}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "weather.missing forecast"


async def test_user_flow_title_from_registry(
    hass: HomeAssistant, entity_registry: er.EntityRegistry
) -> None:
    """Test the title uses the registry name when the entity has no state."""
    entity_registry.async_get_or_create(
        "weather",
        "test",
        "office",
        suggested_object_id="office",
        original_name="Office",
    )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"entity_id": "weather.office"}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Office forecast"


async def test_options_flow(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """Test the update interval is changed from the options and reloads the entry."""
    result = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"update_interval": 60.0}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert loaded_entry.options == {
        "entity_id": SOURCE_ENTITY_ID,
        "update_interval": 60,
    }
    assert loaded_entry.runtime_data.update_interval == timedelta(minutes=60)

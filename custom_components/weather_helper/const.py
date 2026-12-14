"""Constants for the Weather forecast helper integration."""

from __future__ import annotations

import logging
from typing import Final

DOMAIN: Final = "weather_helper"
LOGGER = logging.getLogger(__package__)

CONF_UPDATE_INTERVAL: Final = "update_interval"
DEFAULT_UPDATE_INTERVAL: Final = 30  # minutes
MIN_UPDATE_INTERVAL: Final = 5  # minutes
MAX_UPDATE_INTERVAL: Final = 1440  # minutes

FORECAST_DAILY: Final = "daily"
FORECAST_HOURLY: Final = "hourly"
FORECAST_TWICE_DAILY: Final = "twice_daily"

ATTR_FORECAST: Final = "forecast"
ATTR_FORECAST_TIME: Final = "datetime"

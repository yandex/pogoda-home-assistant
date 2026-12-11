"""Tests for weather forecast subscriptions."""

from unittest.mock import patch

import pytest
from homeassistant.components.weather.const import DATA_COMPONENT
from homeassistant.const import CONF_API_KEY, CONF_NAME, Platform
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.yandex_pogoda.const import ATTR_FORECAST_DATA, DOMAIN


@pytest.mark.asyncio
@pytest.mark.parametrize("_bypass_get_data", ["test_data.json"], indirect=True)
async def test_forecast_subscriptions(
    hass, enable_custom_integrations, _bypass_get_data
):
    """Existing subscribers receive fresh forecasts when the coordinator updates."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="test_device",
        data={CONF_NAME: "Test", CONF_API_KEY: "test"},
    )
    entry.add_to_hass(hass)
    with patch("custom_components.yandex_pogoda.PLATFORMS", [Platform.WEATHER]):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    entity = hass.data[DATA_COMPONENT].get_entity("weather.test")
    hourly_events = []
    twice_daily_events = []
    daily_events = []
    entity.async_subscribe_forecast("hourly", hourly_events.append)
    entity.async_subscribe_forecast("twice_daily", twice_daily_events.append)
    entity.async_subscribe_forecast("daily", daily_events.append)

    forecast_time = "2026-01-01T12:00:00+00:00"
    hourly = {"datetime": forecast_time, "native_temperature": 5}
    twice_daily = {"datetime": forecast_time, "native_temperature": 8, "is_daytime": True}
    midnight = "2026-01-01T00:00:00+00:00"
    night = {"datetime": midnight, "native_temperature": 10, "native_templow": 0, "is_daytime": False}
    twice_daily["condition"] = "cloudy"
    forecasts = {"hourly": [hourly], "twice_daily": [night, twice_daily]}
    entity.coordinator.async_set_updated_data({ATTR_FORECAST_DATA: forecasts})
    await hass.async_block_till_done()

    assert hourly_events == [[{"datetime": forecast_time, "temperature": 5}]]
    assert twice_daily_events == [
        [
            {"datetime": midnight, "temperature": 10, "templow": 0, "is_daytime": False},
            {"datetime": forecast_time, "temperature": 8, "condition": "cloudy", "is_daytime": True},
        ]
    ]
    assert daily_events == [
        [{"datetime": midnight, "temperature": 10, "templow": 0, "condition": "cloudy"}]
    ]
    response = await hass.services.async_call(
        "weather", "get_forecasts", {"entity_id": "weather.test", "type": "daily"},
        blocking=True, return_response=True,
    )
    assert response["weather.test"]["forecast"] == daily_events[0]

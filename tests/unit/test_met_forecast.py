"""Daily forecast extension using Home Assistant's Met.no integration."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.components.met.weather import MetWeather
from homeassistant.components.weather.const import DATA_COMPONENT
from homeassistant.const import (
    CONF_API_KEY,
    CONF_ELEVATION,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_NAME,
    Platform,
)
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.yandex_pogoda.const import DOMAIN


@pytest.mark.asyncio
@pytest.mark.parametrize("_bypass_get_data", ["test_data.json"], indirect=True)
@pytest.mark.parametrize("location", ["home", "fixed", "different"])
async def test_daily_extension(
    hass, enable_custom_integrations, _bypass_get_data, location
):
    """Keep Yandex dates, then append only later local dates from the same point."""
    await hass.config.async_set_time_zone("Pacific/Kiritimati")
    hass.config.latitude = 1.87
    hass.config.longitude = -157.43
    yandex = MockConfigEntry(
        domain=DOMAIN, unique_id="home", data={CONF_NAME: "Test", CONF_API_KEY: "test"}
    )
    yandex.add_to_hass(hass)
    with patch("custom_components.yandex_pogoda.PLATFORMS", [Platform.WEATHER]):
        assert await hass.config_entries.async_setup(yandex.entry_id)
        await hass.async_block_till_done()

    async def daily_forecast():
        result = await hass.services.async_call(
            "weather",
            "get_forecasts",
            {"entity_id": "weather.test", "type": "daily"},
            blocking=True,
            return_response=True,
        )
        return result["weather.test"]["forecast"]

    original = await daily_forecast()
    assert len(original) == 2  # September 6 and 7 in the Yandex fixture

    if location == "home":
        met_config = {"track_home": True}
    else:
        met_config = {
            CONF_LATITUDE: hass.config.latitude if location == "fixed" else 10,
            CONF_LONGITUDE: hass.config.longitude,
            CONF_ELEVATION: 0,
            CONF_NAME: "Met test",
        }
    met = MockConfigEntry(domain="met", data=met_config)
    met.add_to_hass(hass)
    # Met.no returns local noon as UTC. These dates are September 7 and 8.
    met_data = SimpleNamespace(
        current_weather_data={},
        hourly_forecast=[],
        daily_forecast=[
            {"datetime": "2024-09-06T22:00:00+00:00", "temperature": 42},
            {
                "datetime": "2024-09-07T22:00:00+00:00",
                "temperature": 12,
                "templow": 0,
                "condition": "clearsky_day",
            },
        ],
    )
    with patch(
        "homeassistant.components.met.coordinator.MetWeatherData.fetch_data",
        return_value=met_data,
    ) as fetch:
        assert await hass.config_entries.async_setup(met.entry_id)
        await hass.async_block_till_done()
        expected = list(original)
        if location != "different":
            expected.append(
                {
                    "datetime": "2024-09-07T22:00:00+00:00",
                    "temperature": 12,
                    "templow": 0,
                    "condition": "sunny",
                }
            )
        assert await daily_forecast() == expected
        events = []
        entity = hass.data[DATA_COMPONENT].get_entity("weather.test")
        unsubscribe = entity.async_subscribe_forecast("daily", events.append)
        await entity.async_update_listeners(("daily",))
        unsubscribe()
        assert events == [expected]
        fetch.assert_awaited_once()

        with patch.object(
            MetWeather, "async_forecast_daily", side_effect=HomeAssistantError("offline")
        ):
            assert await daily_forecast() == original

        met.runtime_data.last_update_success = False
        assert await daily_forecast() == original

    assert await hass.config_entries.async_unload(met.entry_id)
    assert await daily_forecast() == original

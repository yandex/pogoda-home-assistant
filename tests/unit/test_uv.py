"""Tests for UV index in the standard weather update."""

import json
import re
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import load_fixture

from custom_components.yandex_pogoda.const import (
    ATTR_API_UV,
    ATTR_FORECAST_DATA,
)
from custom_components.yandex_pogoda.updater import WeatherUpdater


@pytest.mark.asyncio
async def test_uv_query_and_forecast(hass):
    """Fetch current conditions and forecasts in one request."""
    response = json.loads(load_fixture("test_data.json"))
    weather = response["data"]["weatherByPoint"]
    weather["now"][ATTR_API_UV] = 13
    first_day = weather["forecast"]["days"][0]
    first_day["hours"][0][ATTR_API_UV] = 0
    first_day["hours"][1][ATTR_API_UV] = None
    updater = WeatherUpdater(0, 0, "test", hass, "home")
    reply = MagicMock(status=200, json=AsyncMock(return_value=response))
    with patch("aiohttp.ClientSession.post") as post:
        post.return_value.__aenter__.return_value = reply
        result = await updater.update()

    post.assert_called_once()
    query = post.call_args.kwargs["json"]["query"]
    assert re.search(r"\bnow\s*\{[^}]*\buv\b", query)
    assert re.search(r"\bhours\s*\{[^}]*\buv\b", query)
    assert not re.search(r"\bon Daypart\s*\{[^}]*\buv\b", query)

    assert result[ATTR_API_UV] == 13
    hourly = result[ATTR_FORECAST_DATA]["hourly"]
    assert hourly[0]["uv_index"] == 0
    assert hourly[1]["uv_index"] is None
    assert all(
        "uv_index" not in period
        for period in result[ATTR_FORECAST_DATA]["twice_daily"]
    )

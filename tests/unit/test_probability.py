"""Tests for precipitation probability in the standard weather update."""

import json
import re
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import load_fixture

from custom_components.yandex_pogoda.const import (
    ATTR_API_PREC_PROBABILITY,
    ATTR_FORECAST_DATA,
)
from custom_components.yandex_pogoda.updater import WeatherUpdater


@pytest.mark.asyncio
async def test_probability_query_and_forecast(hass):
    """Fetch current conditions and forecasts in one request."""
    response = json.loads(load_fixture("test_data.json"))
    weather = response["data"]["weatherByPoint"]
    weather["now"][ATTR_API_PREC_PROBABILITY] = 0.7
    first_day = weather["forecast"]["days"][0]
    first_day["hours"][0][ATTR_API_PREC_PROBABILITY] = 0
    first_day["hours"][1][ATTR_API_PREC_PROBABILITY] = None
    first_day["summary"]["night"][ATTR_API_PREC_PROBABILITY] = 1
    updater = WeatherUpdater(0, 0, "test", hass, "home")
    reply = MagicMock(status=200, json=AsyncMock(return_value=response))
    with patch("aiohttp.ClientSession.post") as post:
        post.return_value.__aenter__.return_value = reply
        result = await updater.update()

    post.assert_called_once()
    query = post.call_args.kwargs["json"]["query"]
    assert re.search(r"\bnow\s*\{[^}]*\bprecProbability\b", query)
    assert re.search(r"\bhours\s*\{[^}]*\bprecProbability\b", query)
    assert re.search(r"\bon Daypart\s*\{[^}]*\bprecProbability\b", query)

    assert result[ATTR_API_PREC_PROBABILITY] == 70
    hourly = result[ATTR_FORECAST_DATA]["hourly"]
    assert hourly[0]["precipitation_probability"] == 0
    assert hourly[1]["precipitation_probability"] is None
    night, day = result[ATTR_FORECAST_DATA]["twice_daily"][:2]
    assert night["precipitation_probability"] == 100
    assert day["precipitation_probability"] is None

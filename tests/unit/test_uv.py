"""Tests for optional UV index data."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.yandex_pogoda.const import ATTR_API_UV, ATTR_FORECAST_DATA
from custom_components.yandex_pogoda.updater import WeatherUpdater


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled", [False, True])
async def test_uv_query_and_forecast(hass, enabled):
    """Only request and expose the extra parameter when selected."""
    fixture = Path(__file__).parents[1] / "fixtures" / "test_data.json"
    response = json.loads(fixture.read_text())
    weather = response["data"]["weatherByPoint"]
    weather["now"][ATTR_API_UV] = 13
    first_day = weather["forecast"]["days"][0]
    first_day["hours"][0][ATTR_API_UV] = 0
    first_day["hours"][1][ATTR_API_UV] = None
    updater = WeatherUpdater(
        0, 0, "test", hass, "home", optional_fields=[ATTR_API_UV] if enabled else []
    )
    reply = MagicMock(status=200, json=AsyncMock(return_value=response))
    with patch("aiohttp.ClientSession.post") as post:
        post.return_value.__aenter__.return_value = reply
        result = await updater.update()

    post.assert_called_once()
    query = post.call_args.kwargs["json"]["query"]
    assert query.count(ATTR_API_UV) == (2 if enabled else 0)
    hourly = result[ATTR_FORECAST_DATA]["hourly"]
    if not enabled:
        assert ATTR_API_UV not in result
        assert "uv_index" not in hourly[0]
        return

    assert result[ATTR_API_UV] == 13
    assert [period.get("uv_index") for period in hourly[:2]] == [0, None]
    assert all("uv_index" not in period for period in result[ATTR_FORECAST_DATA]["twice_daily"])

"""Tests for weather condition device triggers."""

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components.weather.const import DATA_COMPONENT
from homeassistant.const import CONF_API_KEY, CONF_NAME, Platform
from homeassistant.helpers import device_registry
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.yandex_pogoda.const import ATTR_API_CONDITION, DOMAIN
from custom_components.yandex_pogoda.device_trigger import async_attach_trigger, async_get_triggers


@pytest.mark.asyncio
@pytest.mark.parametrize("_bypass_get_data", ["test_data.json"], indirect=True)
async def test_condition_trigger(hass, enable_custom_integrations, _bypass_get_data):
    """A UI trigger fires once for a change at the selected location."""
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="home", data={CONF_NAME: "Home", CONF_API_KEY: "test"}
    )
    entry.add_to_hass(hass)
    with patch("custom_components.yandex_pogoda.PLATFORMS", [Platform.WEATHER]):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    device = device_registry.async_get(hass).async_get_device(identifiers={(DOMAIN, "home")})
    triggers = await async_get_triggers(hass, device.id)
    trigger = next(trigger for trigger in triggers if trigger["type"] == "rainy")
    action = AsyncMock()
    detach = await async_attach_trigger(hass, trigger, action, {"trigger_data": {}, "variables": {}})
    try:
        entity = hass.data[DATA_COMPONENT].get_entity("weather.home")
        hass.bus.async_fire(DOMAIN + "_event", {"device_id": "another-location", "type": "rainy"})
        update = {**entity.coordinator.data, ATTR_API_CONDITION: "rainy"}
        entity.coordinator.async_set_updated_data(update)
        entity.coordinator.async_set_updated_data(update)
        await hass.async_block_till_done()
        action.assert_awaited_once()
        event = action.await_args.args[0]["trigger"]["event"]
        assert event.data == {"device_id": "home", "type": "rainy"}
    finally:
        detach()

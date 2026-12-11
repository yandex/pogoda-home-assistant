"""Current precipitation as reported by the binary sensor in Home Assistant."""

import pytest
from homeassistant.const import CONF_API_KEY, CONF_NAME, Platform
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import UpdateFailed
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.yandex_pogoda.const import ATTR_API_CONDITION, DOMAIN, UPDATER


@pytest.mark.asyncio
async def test_current_precipitation(hass, enable_custom_integrations, monkeypatch):
    """Keep wet, dry, unknown and unavailable states distinct."""
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="home", data={CONF_NAME: "Test", CONF_API_KEY: "test"}
    )
    entry.add_to_hass(hass)
    monkeypatch.setattr("custom_components.yandex_pogoda.PLATFORMS", [Platform.BINARY_SENSOR])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "binary_sensor", DOMAIN, "home-current_precipitation"
    )
    assert registry.async_get(entity_id).device_id
    coordinator = hass.data[DOMAIN][entry.entry_id][UPDATER]
    for condition, state in (
        ("rainy", "on"), ("pouring", "on"), ("snowy", "on"),
        ("snowy-rainy", "on"), ("hail", "on"), ("lightning-rainy", "on"),
        ("sunny", "off"), ("clear-night", "off"), ("cloudy", "off"),
        ("partlycloudy", "off"), ("lightning", "unknown"), ("new", "unknown"),
        (None, "unknown"),
    ):
        coordinator.async_set_updated_data({ATTR_API_CONDITION: condition})
        assert hass.states.get(entity_id).state == state

    coordinator.async_set_updated_data({})
    assert hass.states.get(entity_id).state == "unknown"
    coordinator.async_set_update_error(UpdateFailed("offline"))
    assert hass.states.get(entity_id).state == "unavailable"
    coordinator.async_set_updated_data({ATTR_API_CONDITION: "rainy"})
    assert hass.states.get(entity_id).state == "on"

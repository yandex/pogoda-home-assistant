"""Binary sensors derived from the latest Yandex weather report."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTR_API_CONDITION, ATTRIBUTION, DOMAIN, UPDATER
from .updater import WeatherUpdater

WET_CONDITIONS = {"rainy", "pouring", "snowy", "snowy-rainy", "hail", "lightning-rainy"}
DRY_CONDITIONS = {"sunny", "clear-night", "partlycloudy", "cloudy"}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the current precipitation sensor for this location."""
    updater = hass.data[DOMAIN][entry.entry_id][UPDATER]
    async_add_entities([CurrentPrecipitation(updater)])


class CurrentPrecipitation(CoordinatorEntity[WeatherUpdater], BinarySensorEntity):
    """Report whether the current condition explicitly indicates precipitation."""

    _attr_has_entity_name = True
    _attr_translation_key = "current_precipitation"
    _attr_icon = "mdi:weather-rainy"
    _attr_attribution = ATTRIBUTION

    def __init__(self, updater: WeatherUpdater) -> None:
        super().__init__(updater)
        self._attr_unique_id = f"{updater.device_id}-current_precipitation"
        self._attr_device_info = updater.device_info

    @property
    def is_on(self) -> bool | None:
        condition = self.coordinator.data.get(ATTR_API_CONDITION)
        if condition in WET_CONDITIONS:
            return True
        if condition in DRY_CONDITIONS:
            return False
        return None

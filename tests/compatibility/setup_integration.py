"""Install the integration through its config flow on a real Home Assistant core."""

import asyncio
import json
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from homeassistant import bootstrap, config_entries, loader
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er

ROOT = Path(__file__).resolve().parents[2]
DOMAIN = "yandex_pogoda"


async def check_setup(config_dir: str) -> None:
    hass = HomeAssistant(config_dir)
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    hass.config.skip_pip = True
    await bootstrap.async_load_base_functionality(hass)
    try:
        fixture = json.loads((ROOT / "tests/fixtures/test_data.json").read_text())
        fixture["data"]["weatherByPoint"]["now"].update(uv=4, precProbability=0.25)
        with patch(
            "custom_components.yandex_pogoda.updater.WeatherUpdater.request",
            return_value=fixture,
        ) as request:
            form = await hass.config_entries.flow.async_init(
                DOMAIN, context={"source": config_entries.SOURCE_USER}
            )
            assert form["type"] == FlowResultType.FORM, form
            result = await hass.config_entries.flow.async_configure(
                form["flow_id"],
                {"api_key": "test", "name": "Test", "latitude": 51.5, "longitude": 0.1},
            )
            assert result["type"] == FlowResultType.CREATE_ENTRY, result
            await hass.async_block_till_done()
            entry = result["result"]
            assert entry.state is config_entries.ConfigEntryState.LOADED, entry.state
            registry = er.async_get(hass)
            for platform, unique_id, expected in (
                ("weather", entry.unique_id, "sunny"),
                ("sensor", f"{entry.unique_id}-uv", "4"),
                ("sensor", f"{entry.unique_id}-precProbability", "25"),
            ):
                entity_id = registry.async_get_entity_id(platform, DOMAIN, unique_id)
                assert entity_id, unique_id
                state = hass.states.get(entity_id)
                assert state and state.state == expected, (entity_id, state)
            request.assert_awaited_once()
            assert await hass.config_entries.async_unload(entry.entry_id)
    finally:
        await hass.async_stop(force=True)


if __name__ == "__main__":
    print(f"Testing integration setup on Home Assistant {version('homeassistant')}", flush=True)
    with TemporaryDirectory() as config_dir:
        (Path(config_dir) / "custom_components").symlink_to(ROOT / "custom_components")
        asyncio.run(check_setup(config_dir))

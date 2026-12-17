"""Denon AVR Controls."""

from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import entity_registry as er

from .controller import Controller
from .schedule import schedule_store

PLATFORMS = ["button", "number", "select", "sensor", "switch", "time"]
ASSET = "/denon_controls/denon-controls.js"


async def async_setup(hass, config):
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                ASSET, str(Path(__file__).parent / "www" / "denon-controls.js"), False
            )
        ]
    )
    if "frontend" in hass.config.components:
        from homeassistant.components.frontend import add_extra_js_url

        add_extra_js_url(hass, ASSET + "?v=0.2.4")
    return True


async def async_setup_entry(hass, entry: ConfigEntry) -> bool:
    source = hass.config_entries.async_get_entry(entry.data["source"])
    row = er.async_get(hass).async_get(entry.data["registry_id"])
    if not source or not row or row.config_entry_id != source.entry_id:
        raise ConfigEntryNotReady("The linked Denon main zone could not be found")
    entry.runtime_data = Controller(hass, entry, source, row.entity_id)
    await entry.runtime_data.start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    await schedule_store(hass, entry).async_remove()

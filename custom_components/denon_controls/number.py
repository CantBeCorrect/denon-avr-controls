from homeassistant.components.number import NumberEntity, NumberMode

from .catalog import CHANNELS
from .entity import Control


async def async_setup_entry(hass, entry, async_add_entities):
    hub = entry.runtime_data
    async_add_entities(
        [Level(hub, k, name + " trim") for k, name in CHANNELS.items()]
        + [Level(hub, "sleep", "Sleep timer")]
    )


class Level(Control, NumberEntity):
    _attr_mode = NumberMode.BOX

    def __init__(self, hub, key, name):
        super().__init__(hub, key, name)
        sleep = key == "sleep"
        self._attr_native_min_value = 0 if sleep else -12
        self._attr_native_max_value = 119 if sleep else 12
        self._attr_native_step = 1 if sleep else 0.5
        self._attr_native_unit_of_measurement = "min" if sleep else "dB"
        self._attr_icon = "mdi:timer-outline" if sleep else "mdi:speaker"

    @property
    def native_value(self):
        return self.hub.get(self.key)

    async def async_set_native_value(self, value):
        await self.hub.set_value(self.key, value)

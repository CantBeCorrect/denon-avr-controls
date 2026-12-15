from datetime import time

from homeassistant.components.time import TimeEntity

from .catalog import TIMES
from .entity import Control


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        [
            Boundary(entry.runtime_data, key, key.replace("_", " ").capitalize(), True)
            for key in TIMES
        ]
    )


class Boundary(Control, TimeEntity):
    @property
    def native_value(self):
        return time.fromisoformat(self.hub.get(self.key))

    async def async_set_value(self, value):
        await self.hub.configure(self.key, value.strftime("%H:%M"))

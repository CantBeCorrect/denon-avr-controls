from homeassistant.components.switch import SwitchEntity

from .entity import Control


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        [Schedule(entry.runtime_data, "scheduled", "Automatic profiles", True)]
    )


class Schedule(Control, SwitchEntity):
    @property
    def is_on(self):
        return self.hub.get(self.key)

    async def async_turn_on(self, **kwargs):
        await self.hub.configure(self.key, True)

    async def async_turn_off(self, **kwargs):
        await self.hub.configure(self.key, False)

from homeassistant.components.select import SelectEntity

from .catalog import CHOICES, SETTINGS
from .entity import Control


async def async_setup_entry(hass, entry, async_add_entities):
    hub = entry.runtime_data
    async_add_entities(
        [
            Choice(hub, k, name, list(options), False)
            for k, (name, _, options) in CHOICES.items()
        ]
        + [Choice(hub, k, s.name, list(s.options), True) for k, s in SETTINGS.items()]
    )


class Choice(Control, SelectEntity):
    def __init__(self, hub, key, name, options, local):
        super().__init__(hub, key, name, local)
        self._attr_options = options

    @property
    def current_option(self):
        return self.hub.get(self.key)

    async def async_select_option(self, option):
        if self.local:
            await self.hub.configure(self.key, option)
        else:
            await self.hub.set_value(self.key, option)

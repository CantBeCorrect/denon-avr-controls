"""Common entity metadata and state subscription."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .catalog import DOMAIN


class Control(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hub, key, name, local=False):
        self.hub = hub
        self.key = key
        self.local = local
        self._attr_name = name
        self._attr_unique_id = f"{hub.entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, hub.entry.unique_id)},
            name=f"{hub.entry.title} Controls",
            manufacturer="Denon",
            model="AVR companion",
        )

    @property
    def available(self):
        return self.local or self.hub.ready

    @property
    def assumed_state(self):
        return self.key in self.hub.pending

    @property
    def extra_state_attributes(self):
        return {
            "denon_player": self.hub.player,
            "denon_control": self.key,
            "unconfirmed": self.assumed_state,
        }

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        callbacks = self.hub.listeners[self.key]
        callbacks.add(self.async_write_ha_state)
        self.async_on_remove(lambda: callbacks.discard(self.async_write_ha_state))

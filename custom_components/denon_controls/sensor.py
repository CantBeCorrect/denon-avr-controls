from homeassistant.components.sensor import SensorEntity

from .entity import Control


async def async_setup_entry(hass, entry, async_add_entities):
    hub = entry.runtime_data
    async_add_entities(
        [
            Readout(hub, "period", "Scheduled profile", True),
            Readout(hub, "schedule_status", "Schedule status", True),
            Readout(hub, "feedback", "Receiver feedback", True),
            Readout(hub, "delay", "Audio delay"),
        ]
    )


class Readout(Control, SensorEntity):
    @property
    def native_unit_of_measurement(self):
        return "ms" if self.key == "delay" else None

    @property
    def native_value(self):
        return self.hub.get(self.key)

    @property
    def extra_state_attributes(self):
        attrs = super().extra_state_attributes
        if self.key == "schedule_status":
            attrs.update(self.hub.schedule.attributes)
        return attrs

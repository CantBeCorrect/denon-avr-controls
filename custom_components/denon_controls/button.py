from homeassistant.components.button import ButtonEntity

from .catalog import BASS, PROFILES, REMOTE, STEPS
from .entity import Control


async def async_setup_entry(hass, entry, async_add_entities):
    labels = {key: key.replace("_", " ").capitalize() for key in (*REMOTE, *STEPS)}
    labels.update({key: f"Subwoofer {value} dB" for key, value in BASS.items()})
    labels.update(
        {f"apply_{idx}": f"Apply {name}" for idx, name in enumerate(PROFILES)}
    )
    labels.update(
        apply_schedule="Apply schedule now", refresh="Request receiver status"
    )
    async_add_entities(
        [Action(entry.runtime_data, k, name) for k, name in labels.items()]
    )


class Action(Control, ButtonEntity):
    async def async_press(self):
        await self.hub.press(self.key)

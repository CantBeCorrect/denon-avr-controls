"""Pair with a configured main zone without asking for network credentials."""

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers import entity_registry as er

from .catalog import DOMAIN


class DenonControlsFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        registry = er.async_get(self.hass)
        players = {}
        for source in self.hass.config_entries.async_entries("denonavr"):
            if source.entry_id in self._async_current_ids() or source.disabled_by:
                continue
            for row in er.async_entries_for_config_entry(registry, source.entry_id):
                if (
                    row.domain == "media_player"
                    and row.platform == "denonavr"
                    and not row.unique_id.endswith(("-Zone2", "-Zone3"))
                ):
                    players[row.entity_id] = (source, row.id)
        if not players:
            return self.async_abort(reason="no_receivers")
        if user_input and user_input["player"] in players:
            source, registry_id = players[user_input["player"]]
            await self.async_set_unique_id(source.entry_id)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=source.title,
                data={"source": source.entry_id, "registry_id": registry_id},
            )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("player"): vol.In(
                        {
                            key: f"{source.title} · {key}"
                            for key, (source, _) in players.items()
                        }
                    )
                }
            ),
        )

"""Integration smoke test with real HA platforms and an in-memory receiver."""

import asyncio
import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

from homeassistant import bootstrap, core, loader
from homeassistant import config_entries as ce
from homeassistant.helpers import entity_registry as er

PLAYER = "media_player.test_avr"


class AVR:
    telnet_available = True

    def __init__(self):
        self.sent = []
        self.callbacks = set()

    def register_callback(self, key, fn):
        self.callbacks.add(fn)

    def unregister_callback(self, key, fn):
        self.callbacks.remove(fn)

    async def async_send_telnet_commands(self, *args):
        self.sent.extend(args)

    async def async_get_command(self, path):
        self.sent.append(path)

    def emit(self, event, value, zone="Main"):
        for fn in self.callbacks:
            fn(zone, event, value)


class IntegrationTest(unittest.IsolatedAsyncioTestCase):
    async def test_flow_and_entities(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(__file__).resolve().parents[1]
            (Path(d) / "custom_components").symlink_to(root / "custom_components")
            hass = core.HomeAssistant(d)
            loader.async_setup(hass)
            hass.config.skip_pip = True
            with patch.object(bootstrap, "DEFAULT_INTEGRATIONS", set()):
                assert await bootstrap.async_from_config_dict(
                    {
                        "homeassistant": {
                            "time_zone": "UTC",
                            "country": "US",
                            "latitude": 40,
                            "longitude": -74,
                            "elevation": 10,
                        },
                        "http": {"server_port": 18143, "server_host": "127.0.0.1"},
                    },
                    hass,
                )
            self.addAsyncCleanup(hass.async_stop)
            source = ce.ConfigEntry(
                version=1,
                minor_version=1,
                domain="denonavr",
                data={},
                options={},
                title="Test AVR",
                source="user",
                unique_id="test-avr",
                subentries_data=[],
                discovery_keys=MappingProxyType({}),
            )
            receiver = AVR()

            async def setup(hass, entry):
                entry.runtime_data = receiver
                return (
                    None if hasattr(ce, "_async_process_entry_method_result") else True
                )

            with patch("homeassistant.components.denonavr.async_setup_entry", setup):
                await hass.config_entries.async_add(source)
            registry = er.async_get(hass)
            player = registry.async_get_or_create(
                "media_player",
                "denonavr",
                "test-avr-Main",
                suggested_object_id="test_avr",
                config_entry=source,
            )
            assert player.entity_id == PLAYER
            hass.states.async_set(PLAYER, "on", {"source": "TV"})
            flow = hass.config_entries.flow
            form = await flow.async_init("denon_controls", context={"source": "user"})
            assert form["type"] == "form", form
            result = await flow.async_configure(form["flow_id"], {"player": PLAYER})
            assert result["type"] == "create_entry", result
            entry = result["result"]
            assert entry.state == ce.ConfigEntryState.LOADED, entry.state
            hub = entry.runtime_data
            # Hold back startup completion as a slow unrelated integration would.
            assert hass.state is core.CoreState.not_running
            assert hub.schedule.started and hub.ready
            assert len(receiver.callbacks) == 1
            assert hub.timer
            ids = {
                s.attributes["denon_control"]: s.entity_id
                for s in hass.states.async_all()
                if "denon_control" in s.attributes
            }
            assert len(ids) > 100, len(ids)

            def value(k):
                return hass.states.get(ids[k]).state

            async def call(key, action, **kw):
                await hass.services.async_call(
                    ids[key].split(".")[0],
                    action,
                    {"entity_id": ids[key], **kw},
                    blocking=True,
                )

            assert value("scheduled") == "off"
            assert value("schedule_status") == "Disabled"
            assert value("weekend_start") == "09:30:00"
            assert value("weekday_end") == "22:00:00"
            assert value("SW") == "unknown"
            receiver.emit("CV", "SW 495")
            receiver.emit("CV", "SW 41", "Zone2")
            assert float(value("SW")) == -0.5
            await call("SW", "set_value", value=-6)
            assert receiver.sent[-1] == "CVSW 44"
            assert hass.states.get(ids["SW"]).attributes["unconfirmed"]
            receiver.emit("CV", "SW 44")
            assert not hass.states.get(ids["SW"]).attributes["unconfirmed"]
            await call("compression", "select_option", option="Medium")
            assert receiver.sent[-1] == "PSDRC MID"
            await call("dynamic_volume", "select_option", option="Medium")
            assert receiver.sent[-1] == "PSDYNVOL MED"
            await call("weekday_start", "set_value", time="08:30:00")
            await call("profile_2_center", "select_option", option="2 dB")
            await call("apply_2", "press")
            assert receiver.sent[-2:] == ["CVSW 44", "CVC 52"]
            receiver.telnet_available = False
            await call("bass_down", "press")
            assert receiver.sent[-1] == "/goform/formiPhoneAppDirect.xml?CVSW%20DOWN"
            hass.states.async_set(PLAYER, "off")
            await hass.async_block_till_done()
            assert value("SW") == "unavailable"
            await call("scheduled", "turn_on")
            assert value("scheduled") == "on"
            assert value("schedule_status") == "Waiting for receiver"
            count = len(receiver.sent)
            hass.states.async_set(PLAYER, "idle", {"source": "TV"})
            await asyncio.sleep(4.5)
            assert receiver.sent[count].endswith(
                "CVSW%2050" if hub.period == "day_profile" else "CVSW%2044"
            )
            assert value("schedule_status") == "Sent"
            info = hass.states.get(ids["schedule_status"]).attributes
            assert info["last_applied_profile"] == value("period")
            assert info["last_applied"] and info["next_transition"]
            await call("SW", "set_value", value=-3)
            assert value("schedule_status") == "Manual override"
            count = len(receiver.sent)
            assert hass.state is core.CoreState.not_running
            assert not hub.timer
            await hass.async_start()
            await hass.async_block_till_done()
            assert value("schedule_status") == "Manual override"
            assert not hub.timer and not hub.schedule.task
            assert len(receiver.sent) == count
            assert len(receiver.callbacks) == 1
            assert await hass.config_entries.async_reload(entry.entry_id)
            hub = entry.runtime_data
            assert hub.timer
            hub.timer.cancel()
            hub.settled()
            assert value("schedule_status") == "Manual override"
            assert hub.schedule.task is None
            assert len(receiver.sent) == count
            checkpoint = (
                Path(d) / ".storage" / f"denon_controls.{entry.entry_id}.schedule"
            )
            assert checkpoint.exists()
            assert value("weekday_start") == "08:30:00"
            assert len(receiver.callbacks) == 1
            assert await hass.config_entries.async_unload(entry.entry_id)
            assert not receiver.callbacks
            await hass.config_entries.async_remove(entry.entry_id)
            assert not checkpoint.exists()

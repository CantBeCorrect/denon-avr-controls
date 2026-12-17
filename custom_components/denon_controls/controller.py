"""One companion per main zone."""

import asyncio
import logging
from collections import defaultdict
from urllib.parse import quote

from denonavr.exceptions import DenonAvrError
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .catalog import (
    ACTIVE,
    BASS,
    PROFILES,
    QUERIES,
    REMOTE,
    SETTINGS,
    STEPS,
    TIMES,
    decode,
    encode,
    is_day,
    profile_changes,
)
from .schedule import Schedule

_LOGGER = logging.getLogger(__name__)


class Controller:
    def __init__(self, hass, entry, source, player):
        self.hass = hass
        self.entry = entry
        self.source = source
        self.player = player
        self.link = None
        self.values = {}
        self.pending = set()
        self.listeners = defaultdict(set)
        self.lock = asyncio.Lock()
        self.generation = 0
        self.timer = None
        self.tasks = set()
        self.live = False
        self.schedule = Schedule(self)
        self.current_source = self.player_source
        self.was_on = self.active

    @property
    def active(self):
        state = self.hass.states.get(self.player)
        return bool(
            state and not state.attributes.get("restored") and state.state in ACTIVE
        )

    @property
    def player_source(self):
        state = self.hass.states.get(self.player)
        source = state.attributes.get("source") if state else None
        return None if source in ("unknown", "unavailable") else source

    @property
    def ready(self):
        return self.active and self.link is not None

    @property
    def period(self):
        return (
            "day_profile"
            if is_day(dt_util.now(), self.entry.options)
            else "night_profile"
        )

    @property
    def connected(self):
        return bool(self.link and getattr(self.link, "telnet_available", False))

    def get(self, key):
        if key == "scheduled":
            return self.entry.options.get(key, False)
        if key in SETTINGS:
            return self.entry.options.get(key, SETTINGS[key].default)
        if key in TIMES:
            return self.entry.options.get(key, TIMES[key])
        if key == "period":
            return self.get(self.period)
        if key == "schedule_status":
            return self.schedule.status
        if key == "feedback":
            return (
                "Standby"
                if not self.ready
                else ("Live" if self.connected else "Send only")
            )
        return self.values.get(key)

    @callback
    def signal(self, *keys):
        for key in keys or list(self.listeners):
            for fn in tuple(self.listeners[key]):
                fn()

    async def start(self):
        await self.schedule.load()
        self.entry.async_on_unload(self.schedule.flush)
        self.entry.async_on_unload(self.close)
        self.entry.async_on_unload(
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self.stopping)
        )
        # The stock Denon entry owns the connection. Start observing it even
        # while unrelated integrations are still working through setup.
        self.schedule.started = True
        self.entry.async_on_unload(self.source.async_on_state_change(self.bind))
        self.entry.async_on_unload(
            async_track_state_change_event(self.hass, [self.player], self.state_event)
        )
        self.entry.async_on_unload(
            async_track_time_change(self.hass, self.tick, second=0)
        )
        self.was_on, self.current_source = self.active, self.player_source
        self.bind()
        self.entry.async_on_unload(async_at_started(self.hass, self.startup_complete))

    @callback
    def startup_complete(self, hass):
        # Recheck the clock and connection without resetting the settling
        # timer, cancelling pending retries or forcing a profile application.
        if self.schedule.started:
            self.tick(dt_util.now())

    async def stopping(self, event):
        self.close()
        await self.schedule.flush()

    @callback
    def bind(self):
        if not self.schedule.started:
            return
        if self.link:
            self.link.unregister_callback("ALL", self.receive)
        self.link = (
            getattr(self.source, "runtime_data", None)
            if self.source.state == ConfigEntryState.LOADED
            else None
        )
        if self.link:
            self.link.register_callback("ALL", self.receive)
        reconnect = self.connected and not self.live and self.generation > 0
        self.live = self.connected
        self.reset(reconnect=reconnect)

    @callback
    def close(self):
        self.schedule.started = False
        self.schedule.cancel()
        self.generation += 1
        if self.link:
            self.link.unregister_callback("ALL", self.receive)
            self.link = None
        if self.timer:
            self.timer.cancel()
        for task in tuple(self.tasks):
            task.cancel()

    def launch(self, coro):
        task = self.entry.async_create_background_task(
            self.hass, coro, "Denon controls sync", eager_start=False
        )
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    @callback
    def reset(self, *, reconnect=False):
        self.schedule.cancel()
        self.generation += 1
        self.values.clear()
        self.pending.clear()
        self.signal()
        if self.timer:
            self.timer.cancel()
        self.timer = None
        if self.ready:
            self.timer = self.hass.loop.call_later(4, self.settled)

        self.schedule.evaluate(reconnect=reconnect)

    @callback
    def settled(self):
        self.timer = None
        self.schedule.evaluate()
        if self.connected:
            self.launch(self.sync())

    @callback
    def state_event(self, event):
        active, source = self.active, self.player_source
        if active != self.was_on or (active and source != self.current_source):
            self.was_on, self.current_source = active, source
            self.reset()
        elif not active:
            # Unavailable -> off is significant even though neither is active.
            self.schedule.evaluate()

    @callback
    def tick(self, now):
        reconnect = self.connected and not self.live
        if self.live != self.connected:
            self.live = self.connected
            self.values.clear()
            self.pending.clear()
            self.signal()
        self.schedule.evaluate(reconnect=reconnect)
        if reconnect and self.ready and not self.timer:
            self.launch(self.sync())

    @callback
    def receive(self, zone, event, parameter):
        if zone not in ("Main", "All") or not self.ready:
            return
        pair = decode(event + parameter)
        if pair:
            key, value = pair
            previous = None if key in self.pending else self.values.get(key)
            self.schedule.receive(key, value, previous)
            self.values[key] = value
            self.pending.discard(key)
            self.signal(key)

    async def sync(self):
        try:
            await self.refresh()
        except HomeAssistantError as err:
            _LOGGER.warning("Denon sync failed for %s: %s", self.player, err)

    async def query(self, query, generation):
        self.check(generation)
        if not self.connected:
            raise HomeAssistantError("Telnet feedback unavailable")
        try:
            await self.link.async_send_telnet_commands(query)
        except (DenonAvrError, TimeoutError, OSError) as err:
            raise HomeAssistantError("Denon status request failed") from err

    async def refresh(self):
        generation = self.generation
        for query in QUERIES:
            async with self.lock:
                if (
                    not self.ready
                    or not self.connected
                    or generation != self.generation
                ):
                    return
                await self.query(query, generation)
            await asyncio.sleep(0.075)

    async def configure(self, key, value):
        if key in SETTINGS and value not in SETTINGS[key].options:
            raise ValueError(key)
        if self.get(key) == value:
            return
        self.hass.config_entries.async_update_entry(
            self.entry, options={**self.entry.options, key: value}
        )
        self.signal(key, "period")
        if key in (*TIMES, "scheduled", "day_profile", "night_profile"):
            trigger = "Schedule edited"
            if key == "scheduled":
                trigger = "Schedule enabled" if value else "Schedule disabled"
            self.schedule.evaluate(trigger, edited=True)

    def check(self, generation):
        if not self.ready or generation != self.generation:
            raise HomeAssistantError("Receiver is off, disconnected or changed source")

    async def send(self, cmd, generation, key=None, value=None):
        self.check(generation)
        if key:
            self.values[key] = value
            self.pending.add(key)
            self.signal(key)
        try:
            if self.connected:
                await self.link.async_send_telnet_commands(cmd)
            else:
                await self.link.async_get_command(
                    "/goform/formiPhoneAppDirect.xml?" + quote(cmd, safe="")
                )
        except (DenonAvrError, TimeoutError, OSError) as exc:
            if key and key in self.pending:
                self.pending.remove(key)
                self.values.pop(key, None)
                self.signal(key)
            raise HomeAssistantError(f"Could not send {cmd} to the receiver") from exc
        await asyncio.sleep(0.1)

    async def set_value(self, key, value):
        cmd = encode(key, value)
        self.schedule.manual(key)
        generation = self.generation
        async with self.lock:
            await self.send(cmd, generation, key, value)

    async def apply_profile(self, name):
        self.schedule.manual()
        generation = self.generation
        async with self.lock:
            self.check(generation)
            for key, value in profile_changes(name, self.entry.options):
                await self.send(encode(key, value), generation, key, value)

    async def press(self, key):
        if key == "refresh":
            if not self.connected:
                raise HomeAssistantError(
                    "Enable Use Telnet in Denon AVR Network Receivers to refresh"
                )
            await self.refresh()
            return
        if key == "apply_schedule":
            if self.get("scheduled"):
                self.schedule.evaluate("Apply now")
            else:
                await self.apply_profile(self.get(self.period))
            return
        if key.startswith("apply_"):
            await self.apply_profile(PROFILES[int(key[-1])])
            return
        if key in BASS:
            await self.set_value("SW", BASS[key])
            return
        cmd = STEPS.get(key) or REMOTE[key]
        changed = {
            "cycle_display": "display",
            "delay_up": "delay",
            "delay_down": "delay",
        }.get(key)
        if key in STEPS:
            changed = "SW" if key.startswith("bass") else "C"
        if changed:
            self.schedule.manual(changed)
        elif key.startswith("quick_"):
            self.schedule.manual()
        generation = self.generation
        async with self.lock:
            await self.send(cmd, generation, changed)
        if key.startswith("quick_") and self.ready and self.connected:
            self.launch(self.sync())

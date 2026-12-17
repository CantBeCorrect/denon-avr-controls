"""Recover missed profile changes without continuously enforcing a profile."""

import asyncio
import logging
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .catalog import CHANNELS, CHOICES, DOMAIN, TIMES, encode, is_day, profile_changes

_LOGGER = logging.getLogger(__name__)
RETRIES = (5, 15, 30)
CONFIRM_TIMEOUT = 5


def schedule_store(hass, entry):
    return Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.schedule", atomic_writes=True)


def next_transition(now, options, *, backwards=False):
    """Find the adjacent real period change, including midnight and DST jumps.

    Walk actual UTC minutes so nonexistent and repeated wall times follow
    is_day exactly. Cache the result until the boundary or a schedule edit.
    """
    if all(
        options.get(k + "_start", TIMES[k + "_start"])
        == options.get(k + "_end", TIMES[k + "_end"])
        for k in ("weekday", "weekend")
    ):
        return None
    day = is_day(now, options)
    start = int(now.timestamp()) // 60
    for offset in range(1, 8 * 1440 + 1):
        minute = start - offset if backwards else start + offset
        if is_day(datetime.fromtimestamp(minute * 60, now.tzinfo), options) != day:
            return (minute + int(backwards)) * 60
    return None


def stamp(value):
    return datetime.fromtimestamp(value, UTC).isoformat() if value is not None else None


@dataclass
class History:
    """JSON-safe per-entry checkpoint. All times are UTC epoch seconds."""

    evaluated: float | None = None
    transition: float | None = None
    next_at: float | None = None
    zone: str | None = None
    period: str | None = None
    power: str | None = None
    off_since: float | None = None
    source: str | None = None
    trigger: str | None = None
    applied: float | None = None
    profile: str | None = None
    manual: float | None = None
    override: bool = False
    result: str = "Preserved"
    target: str | None = None
    expected: dict = field(default_factory=dict)
    confirmed: list = field(default_factory=list)
    sent: list = field(default_factory=list)
    retries: int = 0
    error: str | None = None

    @property
    def outstanding(self):
        return [
            k for k in self.expected if k not in self.confirmed and k not in self.sent
        ]


class Schedule:
    def __init__(self, hub):
        self.hub = hub
        self.store = schedule_store(hub.hass, hub.entry)
        self.state = History()
        self.started = False
        self.task = None
        self.retry = None
        self.retry_at = None
        self.observed = {}
        self.feedback = asyncio.Event()
        self.startup_edit = None

    async def load(self):
        if data := await self.store.async_load():
            self.state = History(**data)

    def publish(self, save=True):
        self.hub.signal("schedule_status")
        if save:
            self.store.async_delay_save(lambda: asdict(self.state), 0.25)

    async def flush(self):
        await self.store.async_save(asdict(self.state))

    @property
    def status(self):
        if not self.hub.get("scheduled"):
            return "Disabled"
        if not self.hub.ready:
            return "Waiting for receiver"
        if not self.started or self.hub.timer:
            return "Settling"
        if self.task:
            return "Applying"
        if self.retry:
            return "Retrying"
        if self.state.override and not self.state.outstanding:
            return "Manual override"
        return self.state.result

    @property
    def attributes(self):
        s = self.state
        return {
            "scheduled_profile": self.hub.get("period"),
            "last_applied_profile": s.profile,
            "last_applied": stamp(s.applied),
            "last_trigger": s.trigger,
            "last_evaluation": stamp(s.evaluated),
            "last_transition": stamp(s.transition),
            "last_manual_adjustment": stamp(s.manual),
            "next_transition": stamp(s.next_at),
            "retry_count": s.retries,
            "next_retry": stamp(self.retry_at),
            "confirmed": list(s.confirmed),
            "outstanding": s.outstanding,
            "total": len(s.expected),
            "last_error": s.error,
        }

    def cancel(self):
        if self.retry:
            self.retry.cancel()
            self.retry = self.retry_at = None
        if self.task:
            self.task.cancel()
            self.task = None
        self.observed.clear()

    def _begin(self, trigger):
        self.cancel()
        s = self.state
        s.trigger = trigger
        s.retries = 0
        s.error = None
        s.confirmed.clear()
        s.sent.clear()
        s.override = False
        s.result = "Preserved"
        s.target = self.hub.get("period") if self.hub.get("scheduled") else None
        s.expected = (
            dict(profile_changes(s.target, self.hub.entry.options)) if s.target else {}
        )
        _LOGGER.debug(
            "%s: %s, scheduled profile %s", self.hub.player, trigger, s.target
        )

    def evaluate(self, trigger=None, *, reconnect=False, edited=False):
        """Observe all events, but only create work for a qualifying trigger."""
        if not self.started:
            if edited:
                self.startup_edit = trigger
            return
        if self.startup_edit:
            trigger, edited = self.startup_edit, True
            self.startup_edit = None
        hub, s = self.hub, self.state
        now = dt_util.now()
        ts = now.timestamp()
        period = hub.period
        due = s.next_at is not None and ts >= s.next_at
        changed = s.period is not None and s.period != period
        recalc = (
            edited
            or due
            or changed
            or s.period is None
            or s.zone != str(now.tzinfo)
            or (s.evaluated is not None and ts < s.evaluated)
        )
        if recalc:
            if due or changed:
                if due and ts - s.next_at >= 60 and not edited:
                    s.transition = next_transition(
                        now, hub.entry.options, backwards=True
                    )
                else:
                    s.transition = s.next_at if due else ts
                trigger = trigger or (
                    "Day started" if period == "day_profile" else "Night started"
                )
            s.next_at = next_transition(now, hub.entry.options)
            s.zone = str(now.tzinfo)
            s.period = period
            hub.signal("period")

        dirty = recalc or trigger is not None
        s.evaluated = ts
        player = hub.hass.states.get(hub.player)
        # An absent player, a dropped connection or a restored placeholder
        # gives no evidence that the AVR actually entered standby.
        if player and not player.attributes.get("restored"):
            if player.state == "off" and s.power != "off":
                s.power, s.off_since = "off", ts
                dirty = True
            elif hub.active:
                if s.off_since is not None:
                    elapsed = ts - s.off_since
                    _LOGGER.debug("%s: standby lasted %.2fs", hub.player, elapsed)
                    if elapsed >= 60:
                        trigger = trigger or "Power on after standby"
                dirty |= s.power != "on"
                s.power, s.off_since = "on", None
                if source := hub.player_source:
                    if s.source and source != s.source:
                        trigger = trigger or "Input changed"
                    dirty |= source != s.source
                    s.source = source

        if trigger and (hub.get("scheduled") or edited):
            self._begin(trigger)
        if reconnect and s.result == "Unverified" and s.outstanding and not s.target:
            # Keep this recovery pending even if the receiver is still settling.
            s.target = hub.get("period")
            s.retries = 0
            dirty = True
        if not hub.get("scheduled") or not hub.ready or hub.timer:
            _LOGGER.debug("%s: schedule %s, %s", hub.player, period, self.status)
            self.publish(dirty)
            return
        if reconnect and self.retry:
            self.retry.cancel()
            self.retry = self.retry_at = None
        if s.target and not self.task and not self.retry:
            self.task = hub.launch(self._apply())
            dirty = True
        _LOGGER.debug("%s: schedule %s, %s", hub.player, period, self.status)
        self.publish(dirty)

    def manual(self, key=None):
        """Protect a manual change while allowing unrelated fields to finish."""
        if not self.hub.get("scheduled"):
            return
        s = self.state
        if (
            key is not None
            and key not in s.expected
            and key
            not in dict(profile_changes(self.hub.get("period"), self.hub.entry.options))
        ):
            return
        s.manual = dt_util.now().timestamp()
        s.override = True
        if key is None:
            s.expected.clear()
            s.confirmed.clear()
            s.sent.clear()
        else:
            s.expected.pop(key, None)
            for keys in (s.confirmed, s.sent):
                if key in keys:
                    keys.remove(key)
        if not s.outstanding:
            self.cancel()
            s.target = s.error = None
        _LOGGER.debug("%s: manual override for %s", self.hub.player, key or "profile")
        self.publish()

    def receive(self, key, value, previous):
        s = self.state
        if self.task and key in self.observed:
            self.observed[key] = value
            self.feedback.set()
        elif (
            not self.task
            and key in s.outstanding
            and value == s.expected[key]
            and (self.retry or s.result == "Unverified")
        ):
            # A slow receiver can report the correct value between attempts.
            s.confirmed.append(key)
            if not s.outstanding:
                self.cancel()
                self._complete()
            self.publish()
        elif (key in s.confirmed and value != s.expected[key]) or (
            not self.task and previous is not None and value != previous
        ):
            self.manual(key)

    def _complete(self):
        s = self.state
        s.result = "Sent" if s.sent else "Verified"
        s.applied = dt_util.now().timestamp()
        s.profile, s.target = s.target or self.hub.get("period"), None
        s.error = None
        _LOGGER.debug("%s: %s %s", self.hub.player, s.profile, s.result)

    def _retry(self):
        self.retry = self.retry_at = None
        self.evaluate()

    def _failure(self, error, transport):
        s = self.state
        if error != s.error:
            _LOGGER.warning("%s: %s", self.hub.player, error)
        s.error = error
        if not transport and s.retries >= len(RETRIES):
            s.result = "Unverified"
            s.target = None
            return
        delay = RETRIES[s.retries] if s.retries < len(RETRIES) else 60
        s.retries += 1
        self.retry_at = dt_util.now().timestamp() + delay
        self.retry = self.hub.hass.loop.call_later(delay, self._retry)
        _LOGGER.debug("%s: retry in %ss", self.hub.player, delay)

    def _current(self):
        return (
            self.task is asyncio.current_task()
            and self.hub.ready
            and self.hub.get("scheduled")
            and self.state.period == self.hub.period
            and self.state.target == self.hub.get("period")
        )

    async def _apply(self):
        hub, s = self.hub, self.state
        try:
            async with hub.lock:
                generation = hub.generation
                for key in s.outstanding:
                    if not self._current():
                        return
                    if key not in s.expected:
                        continue
                    value = s.expected[key]
                    live = hub.connected
                    if live:
                        self.observed[key] = None
                    await hub.send(encode(key, value), generation, key, value)
                    if not live and key in s.expected and self._current():
                        s.sent.append(key)
            if not self._current():
                return
            await self._verify(generation)
            if not self._current():
                return
            self._record_matches()
            if s.outstanding:
                self._failure(
                    "No matching feedback for " + ", ".join(s.outstanding), False
                )
                return
            self._complete()
        except HomeAssistantError as err:
            if self._current():
                self._record_matches()
                if s.outstanding:
                    self._failure(str(err), True)
                else:
                    self._complete()
        finally:
            if self.task is asyncio.current_task():
                self.task = None
                self.observed.clear()
                self.publish()
                if self.started and s.period != hub.period:
                    self.evaluate()

    def _record_matches(self):
        for key in self.state.outstanding:
            if self.observed.get(key) == self.state.expected[key]:
                self.state.confirmed.append(key)

    async def _verify(self, generation):
        """Use actual callbacks, never the controller's optimistic entity values."""
        s = self.state

        def missing():
            return [k for k in s.outstanding if self.observed.get(k) != s.expected[k]]

        queries = dict.fromkeys(
            "CV?" if k in CHANNELS else CHOICES[k][1] + "?" for k in missing()
        )
        for query in queries:
            async with self.hub.lock:
                if not self._current():
                    return
                await self.hub.query(query, generation)
        try:
            async with asyncio.timeout(CONFIRM_TIMEOUT):
                while missing() and self._current():
                    self.feedback.clear()
                    await self.feedback.wait()
        except TimeoutError:
            pass

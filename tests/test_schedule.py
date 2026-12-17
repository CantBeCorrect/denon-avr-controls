"""Simulate local time, receiver feedback and controller restarts."""

import asyncio
import unittest
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntryState
from homeassistant.util import dt as dt_util

from custom_components.denon_controls.controller import Controller
from custom_components.denon_controls.schedule import next_transition


class Boundaries(unittest.TestCase):
    def test_real_minutes(self):
        zone = ZoneInfo("America/New_York")
        for start, options, due in (
            ("2026-03-06 21:59", {}, "2026-03-06 22:00"),
            ("2026-03-07 09:00", {}, "2026-03-07 09:30"),
            ("2026-03-06 23:59", {"weekend_start": "00:00"}, "2026-03-07 00:00"),
            ("2026-03-08 01:59", {"weekend_start": "02:30"}, "2026-03-08 03:00"),
            (
                "2026-03-08 22:31",
                {"weekend_start": "20:00", "weekend_end": "02:00"},
                "2026-03-09 00:00",
            ),
        ):
            with self.subTest(start=start):
                now = datetime.fromisoformat(start).replace(tzinfo=zone)
                expected = datetime.fromisoformat(due).replace(tzinfo=zone)
                self.assertEqual(next_transition(now, options), expected.timestamp())
        fall = datetime(2026, 11, 1, 1, 55, tzinfo=zone)
        options = {"weekend_start": "01:30"}
        repeated = fall.replace(minute=0, fold=1)
        self.assertEqual(next_transition(fall, options), repeated.timestamp())
        self.assertEqual(
            next_transition(repeated, options), repeated.replace(minute=30).timestamp()
        )
        self.assertIsNone(
            next_transition(fall, {"weekday_end": "09:00", "weekend_end": "09:30"})
        )


class SchedulerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.now = datetime(2026, 3, 5, 21, 59, tzinfo=UTC)
        self.enterContext(patch.object(dt_util, "now", side_effect=lambda: self.now))
        self.enterContext(
            patch("custom_components.denon_controls.schedule.CONFIRM_TIMEOUT", 0.001)
        )
        self.store = Mock(
            async_load=AsyncMock(return_value=None), async_save=AsyncMock()
        )
        self.enterContext(
            patch(
                "custom_components.denon_controls.schedule.schedule_store",
                return_value=self.store,
            )
        )
        self.player = SimpleNamespace(state="on", attributes={"source": "TV"})
        self.hass = Mock(loop=asyncio.get_running_loop())
        self.hass.states.get.return_value = self.player
        self.entry = Mock(options={"scheduled": True})
        self.entry.async_create_background_task.side_effect = (
            lambda hass, coro, name, **kw: asyncio.create_task(coro)
        )
        self.hass.config_entries.async_update_entry.side_effect = (
            lambda entry, options: setattr(entry, "options", options)
        )
        self.link = Mock(telnet_available=True)
        self.link.async_send_telnet_commands = AsyncMock(side_effect=self.send)
        self.link.async_get_command = AsyncMock()
        self.source = SimpleNamespace(
            state=ConfigEntryState.LOADED, runtime_data=self.link
        )
        self.commands = []
        self.silent = set()
        await self.create()

    async def create(self):
        self.hub = Controller(self.hass, self.entry, self.source, "media_player.test")
        self.addCleanup(self.hub.close)
        self.hub.sync = AsyncMock()
        self.schedule = self.hub.schedule
        await self.schedule.load()
        self.schedule.started = True
        self.hub.bind()

    async def restart(self, seconds):
        await self.schedule.flush()
        self.store.async_load.return_value = self.store.async_save.call_args.args[0]
        self.hub.close()
        self.advance(seconds)
        await self.create()
        await self.settle()

    async def send(self, command):
        self.commands.append(command)
        if command not in self.silent and not command.endswith("?"):
            self.hub.receive("Main", command[:2], command[2:])

    async def settle(self):
        if self.hub.timer:
            self.hub.timer.cancel()
            self.hub.settled()
        if self.schedule.task:
            await self.schedule.task

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)

    def state(self, state, source=None):
        self.player.state = state
        self.player.attributes = {"source": source} if source else {}
        self.hub.state_event(None)

    async def retry(self):
        self.advance(self.schedule.retry_at - self.now.timestamp())
        self.schedule.retry.cancel()
        self.schedule._retry()
        await self.settle()

    async def test_initial_baseline_and_restart(self):
        await self.settle()
        self.assertEqual(self.schedule.status, "Preserved")
        await self.hub.set_value("SW", -3)
        await self.restart(20)
        self.assertEqual(self.schedule.status, "Manual override")
        self.assertEqual(self.commands, ["CVSW 47"])
        await self.restart(41)
        self.assertEqual(self.commands[-1], "CVSW 44")
        self.assertEqual(self.schedule.status, "Verified")
        self.assertEqual(self.schedule.attributes["last_applied_profile"], "Night")
        await self.restart(86400)
        self.assertEqual(self.commands, ["CVSW 47", "CVSW 44", "CVSW 44"])

    async def test_transition_during_slow_ha_startup(self):
        await self.settle()
        self.advance(60)
        self.hub.tick(self.now)
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44"])
        self.advance(40)
        self.hub.startup_complete(self.hass)
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44"])
        self.link.register_callback.assert_called_once()

    async def test_startup_catches_missed_tick_without_restarting_settle(self):
        timer = self.hub.timer
        self.advance(60)
        self.hub.startup_complete(self.hass)
        self.assertIs(self.hub.timer, timer)
        self.assertFalse(timer.cancelled())
        self.assertEqual(self.commands, [])
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44"])

    async def test_denon_loads_after_ha_startup(self):
        self.source.state = ConfigEntryState.SETUP_IN_PROGRESS
        self.hub.bind()
        self.advance(100)
        self.hub.startup_complete(self.hass)
        self.assertEqual(self.schedule.status, "Waiting for receiver")
        self.assertIsNone(self.hub.timer)
        self.assertEqual(self.commands, [])
        self.source.state = ConfigEntryState.LOADED
        self.hub.bind()
        self.assertEqual(self.schedule.status, "Settling")
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44"])

    async def test_standby_cutoff(self):
        self.now = self.now.replace(hour=17)
        await self.settle()
        for seconds in (1, 30, 59, 60, 61):
            with self.subTest(seconds=seconds):
                await self.hub.set_value("SW", -3)
                self.commands.clear()
                self.state("off")
                self.advance(seconds)
                self.state("idle", "TV")
                await self.settle()
                self.assertEqual(self.commands, ["CVSW 50"] if seconds >= 60 else [])

    async def test_off_across_restart(self):
        await self.settle()
        self.state("off")
        await self.restart(35)
        self.advance(10)
        self.state("on", "TV")
        await self.settle()
        self.assertEqual(self.commands, [])
        self.state("off")
        await self.restart(90)
        self.assertEqual(self.commands, [])
        self.state("on", "TV")
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44"])

    async def test_short_cycle_over_boundary(self):
        await self.settle()
        self.advance(45)
        self.state("off")
        self.advance(15)
        self.hub.tick(None)
        self.assertEqual(self.schedule.status, "Waiting for receiver")
        self.advance(15)
        self.state("on", "TV")
        self.hub.tick(None)
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44"])

    async def test_no_power_event_during_outage(self):
        self.now = self.now.replace(hour=18)
        await self.settle()
        self.state("unavailable")
        self.advance(300)
        self.state("unknown")
        self.state("on")
        self.state("playing", "TV")
        await self.settle()
        self.hub.bind()
        await self.settle()
        self.assertEqual(self.commands, [])
        self.state("playing", "Music")
        self.state("idle", "Music")
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 50"])
        self.hub.receive("Main", "CV", "SW 42")
        self.assertEqual(self.schedule.status, "Manual override")
        self.link.telnet_available = False
        self.hub.tick(None)
        self.link.telnet_available = True
        self.hub.tick(None)
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 50"])

    async def test_edit_and_apply_now(self):
        await self.settle()
        await self.hub.configure("profile_2_center", "2 dB")
        self.assertEqual(self.commands, [])
        await self.hub.configure("weekday_end", "21:00")
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44", "CVC 52"])
        await self.hub.configure("night_profile", "Normal")
        await self.settle()
        self.assertEqual(self.commands[-1], "CVSW 50")
        await self.hub.configure("scheduled", False)
        await self.hub.press("apply_schedule")
        self.assertEqual(self.schedule.status, "Disabled")
        self.assertEqual(len(self.commands), 4)

    async def test_telnet_silence_partial_retry(self):
        self.entry.options["profile_2_center"] = "2 dB"
        self.silent.add("CVC 52")
        self.advance(60)
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44", "CVC 52", "CV?"])
        self.assertEqual(self.schedule.attributes["confirmed"], ["SW"])
        self.assertEqual(self.schedule.attributes["outstanding"], ["C"])
        for delay in (5, 15, 30):
            self.assertEqual(self.schedule.retry_at, self.now.timestamp() + delay)
            await self.retry()
        self.assertEqual(self.schedule.status, "Unverified")
        self.hub.tick(None)
        self.assertIsNone(self.schedule.task)
        self.silent.clear()
        self.link.telnet_available = False
        self.hub.tick(None)
        self.link.telnet_available = True
        self.hub.tick(None)
        await self.settle()
        self.assertEqual(self.commands.count("CVSW 44"), 1)
        self.assertEqual(self.schedule.status, "Verified")

    async def test_manual_cancels_conflicting_retries(self):
        self.silent.add("CVSW 44")
        self.advance(60)
        await self.settle()
        self.assertEqual(self.schedule.status, "Retrying")
        await self.hub.set_value("SW", -3)
        self.assertIsNone(self.schedule.retry)
        await self.restart(60)
        self.assertEqual(self.schedule.status, "Manual override")
        self.assertEqual(self.commands[-1], "CVSW 47")

    async def test_failed_http_then_reconnect(self):
        self.link.telnet_available = False
        self.link.async_get_command.side_effect = TimeoutError
        self.advance(60)
        self.hub.tick(None)
        await self.settle()
        for _ in range(3):
            await self.retry()
        self.assertEqual(self.schedule.retry_at, self.now.timestamp() + 60)
        self.link.telnet_available = True
        self.hub.tick(None)
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44"])
        self.assertEqual(self.schedule.status, "Verified")
        self.assertIsNone(self.schedule.retry)

    async def test_failed_telnet_then_http(self):
        self.link.async_send_telnet_commands.side_effect = OSError
        self.advance(60)
        await self.settle()
        self.assertEqual(self.schedule.status, "Retrying")
        self.link.telnet_available = False
        await self.retry()
        self.assertEqual(self.schedule.status, "Sent")
        self.assertEqual(self.schedule.attributes["confirmed"], [])
        self.link.async_get_command.assert_awaited_once()

    async def test_disable_and_close(self):
        self.link.async_send_telnet_commands.side_effect = TimeoutError
        self.advance(60)
        await self.settle()
        timer = self.schedule.retry
        await self.hub.configure("scheduled", False)
        self.assertTrue(timer.cancelled())
        self.assertEqual(self.schedule.status, "Disabled")
        await self.hub.configure("scheduled", True)
        await self.settle()
        timer = self.schedule.retry
        self.hub.close()
        self.assertTrue(timer.cancelled())

    async def test_boundary_during_retry(self):
        await self.settle()
        self.silent.add("CVSW 50")
        await self.hub.press("apply_schedule")
        await self.settle()
        self.advance(60)
        self.schedule.retry.cancel()
        self.schedule._retry()
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 50", "CV?", "CVSW 44"])
        self.assertEqual(self.schedule.status, "Verified")

    async def test_standby_spanning_restart_without_boundary(self):
        self.now = self.now.replace(hour=17)
        await self.settle()
        self.state("off")
        await self.restart(55)
        self.advance(5)
        self.state("on", "TV")
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 50"])

    async def test_full_day_offline_reports_latest_transition(self):
        await self.settle()
        await self.restart(86400)
        self.assertEqual(
            self.schedule.attributes["last_transition"], "2026-03-06T09:00:00+00:00"
        )
        self.assertEqual(self.commands, ["CVSW 50"])

    async def test_late_feedback_during_retry(self):
        self.advance(60)
        self.silent.add("CVSW 44")
        await self.settle()
        self.assertEqual(self.schedule.status, "Retrying")
        timer = self.schedule.retry
        self.hub.receive("Main", "CV", "SW 44")
        self.assertTrue(timer.cancelled())
        self.assertEqual(self.schedule.status, "Verified")
        self.assertEqual(self.commands, ["CVSW 44", "CV?"])

    async def test_partial_failure_across_restart(self):
        self.entry.options["profile_2_center"] = "2 dB"
        self.silent.add("CVC 52")
        self.advance(60)
        await self.settle()
        self.silent.clear()
        await self.restart(30)
        self.assertEqual(self.schedule.status, "Verified")
        self.assertEqual(self.commands, ["CVSW 44", "CVC 52", "CV?", "CVC 52"])

    async def test_source_change_mid_application(self):
        self.entry.options["profile_2_center"] = "2 dB"
        self.advance(60)
        self.hub.timer.cancel()
        self.hub.settled()
        await asyncio.sleep(0)
        self.assertEqual(self.commands, ["CVSW 44"])
        self.state("idle", "Music")
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44", "CVSW 44", "CVC 52"])
        self.assertEqual(self.schedule.status, "Verified")

    async def test_manual_change_mid_application(self):
        self.entry.options["profile_2_center"] = "2 dB"
        self.advance(60)
        self.hub.timer.cancel()
        self.hub.settled()
        await asyncio.sleep(0)
        await self.hub.set_value("C", -2)
        await self.settle()
        self.assertEqual(self.commands, ["CVSW 44", "CVC 48"])
        self.assertEqual(self.schedule.status, "Manual override")

    async def test_keep_only_and_disabled(self):
        self.entry.options["profile_2_sub"] = "Keep"
        self.advance(60)
        await self.settle()
        self.assertEqual(self.schedule.status, "Verified")
        await self.hub.configure("scheduled", False)
        self.advance(12 * 3600)
        self.hub.tick(None)
        await self.settle()
        self.assertEqual(self.commands, [])

    async def test_unverified_reconnect_while_settling(self):
        self.advance(60)
        self.silent.add("CVSW 44")
        await self.settle()
        for _ in range(3):
            await self.retry()
        self.assertEqual(self.schedule.status, "Unverified")
        self.source.state = ConfigEntryState.NOT_LOADED
        self.hub.bind()
        self.source.state = ConfigEntryState.LOADED
        self.silent.clear()
        self.hub.bind()
        self.assertEqual(self.schedule.status, "Settling")
        await self.settle()
        self.assertEqual(self.schedule.status, "Verified")
        self.assertEqual(self.commands[-1], "CVSW 44")

    async def test_unchanged_input_with_temporary_placeholders(self):
        await self.settle()
        for source in ("unknown", "unavailable", None, "TV"):
            self.state("on", source)
            await self.settle()
        self.assertEqual(self.commands, [])

    async def test_readback_confirms_without_command_echo(self):
        async def respond(command):
            self.commands.append(command)
            if command == "CV?":
                self.hub.receive("Main", "CV", "SW 44")

        self.link.async_send_telnet_commands.side_effect = respond
        self.advance(60)
        await self.settle()
        self.assertEqual(self.schedule.status, "Verified")
        self.assertEqual(self.commands, ["CVSW 44", "CV?"])

import unittest
from datetime import datetime

from custom_components.denon_controls.catalog import (
    CHANNELS,
    CHOICES,
    decode,
    encode,
    is_day,
    profile_changes,
)


class CatalogTests(unittest.TestCase):
    def test_decibels(self):
        for key in CHANNELS:
            for n in range(-24, 25):
                self.assertEqual(decode(encode(key, n / 2)), (key, n / 2))
        self.assertEqual(encode("SW", -6), "CVSW 44")
        self.assertEqual(encode("SW", -0.5), "CVSW 495")
        self.assertEqual(encode("C", 2), "CVC 52")
        for value in (20, -13, 1.25):
            with self.assertRaises((KeyError, ValueError)):
                encode("C", value)

    def test_modes(self):
        for key, (_, _, choices) in CHOICES.items():
            for value in choices:
                self.assertEqual(decode(encode(key, value)), (key, value))
        self.assertEqual(decode("PSDELAY 050"), ("delay", 50))
        self.assertEqual(decode("PSDRC MID"), ("compression", "Medium"))
        self.assertEqual(decode("PSDYNVOL MED"), ("dynamic_volume", "Medium"))
        self.assertEqual(encode("sleep", 60), "SLP060")
        self.assertEqual(decode("SLPOFF"), ("sleep", 0))
        self.assertIsNone(decode("CVEND"))
        self.assertIsNone(decode("PSDELAY ?"))
        self.assertIsNone(decode("CVSW --"))

    def test_local_schedule(self):
        for date, start, end in (
            ("2026-03-06", "09:00", "22:00"),
            ("2026-03-07", "09:30", "22:30"),
            ("2026-03-08", "09:30", "22:30"),
        ):
            for minute in range(1440):
                stamp = f"{minute // 60:02}:{minute % 60:02}"
                self.assertEqual(
                    is_day(datetime.fromisoformat(f"{date}T{stamp}"), {}),
                    start <= stamp < end,
                )
        self.assertTrue(
            is_day(
                datetime(2026, 3, 7, 23),
                {"weekend_start": "20:00", "weekend_end": "02:00"},
            )
        )
        self.assertFalse(
            is_day(
                datetime(2026, 3, 7, 11),
                {"weekend_start": "12:00", "weekend_end": "12:00"},
            )
        )

    def test_optional_changes(self):
        self.assertEqual(list(profile_changes("Normal", {})), [("SW", 0)])
        self.assertEqual(list(profile_changes("Night", {})), [("SW", -6)])
        self.assertEqual(
            list(
                profile_changes(
                    "Night", {"profile_2_sub": "Keep", "profile_2_surround": "-3 dB"}
                )
            ),
            [("SL", -3), ("SR", -3)],
        )

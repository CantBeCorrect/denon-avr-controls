"""Validate the object expected by each Home Assistant editor."""

import unittest
from pathlib import Path

import yaml


def sample(name):
    path = Path(__file__).resolve().parents[1] / "examples" / f"{name}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class DashboardTests(unittest.TestCase):
    def test_editors(self):
        main = sample("main-view")
        detail = sample("denon-view")
        stack = sample("main-cards")
        full = sample("denon-card")
        self.assertEqual(main["type"], "sections")
        self.assertEqual(detail["type"], "sections")
        self.assertTrue(detail["subview"])
        self.assertEqual(stack["type"], "vertical-stack")
        self.assertEqual(stack["cards"], main["sections"][0]["cards"])
        self.assertEqual(full, detail["sections"][0]["cards"][0])
        self.assertEqual(sample("dashboard")["views"], [main, detail])

        summary, shortcut = stack["cards"]
        self.assertEqual(summary["type"], "custom:denon-controls")
        self.assertEqual(full["type"], summary["type"])
        self.assertEqual(full["entity"], summary["entity"])
        self.assertEqual(full["layout"], "full")
        self.assertEqual(summary["layout"], "summary")
        self.assertEqual(shortcut["type"], "shortcut")
        self.assertEqual(shortcut["tap_action"]["action"], "navigate")
        self.assertEqual(shortcut["tap_action"]["navigation_path"], detail["path"])

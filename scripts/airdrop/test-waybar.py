#!/usr/bin/python3
"""Exercise the status, stop request and folder action without touching the radio."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

DOT = Path(__file__).resolve().parents[2] / "dotfiles"
with patch.dict(os.environ, XDG_RUNTIME_DIR="/unused"):
    ui = runpy.run_path(str(DOT / ".local/bin/obsidian-airdrop"))


class TestAirDrop(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.patch = patch.dict(ui["status"].__globals__, {
            "STATE": self.root, "WINDOW": self.root / "window",
            "DEVICE": self.root / "awdl0", "FOLDER": self.root / "AirDrop",
        })
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_session(self):
        status = ui["status"]
        self.assertEqual(status(), ("off", 0))
        (self.root / "owner").write_text(str(os.getpid()))
        self.assertEqual(status(), ("starting", 0))
        (self.root / "window").mkdir()
        (self.root / "awdl0").mkdir()
        (self.root / "window/until").write_text("1234")
        with patch("time.time", return_value=1165):
            self.assertEqual(status(), ("starting", 0))
            (self.root / "receiver").write_text(str(os.getpid()))
            self.assertEqual(status(), ("active", 69))
            self.assertEqual(ui["display"](*status())["text"].strip(), "1:09")
            ui["toggle"]()
            self.assertTrue((self.root / "stop").exists())
            self.assertEqual(status(), ("stopping", 0))
        (self.root / "stop").unlink()
        self.assertEqual(status()[0], "stopping")
        (self.root / "owner").unlink()
        self.assertEqual(status()[0], "unavailable")

    def test_cancel_start(self):
        (self.root / "owner").write_text(str(os.getpid()))
        with patch("subprocess.run"):
            ui["toggle"]()
        self.assertEqual(ui["status"]()[0], "stopping")

    def test_open(self):
        with patch("os.execlp") as launch:
            ui["main"]("open")
        self.assertTrue((self.root / "AirDrop").is_dir())
        launch.assert_called_once_with("dolphin", "dolphin", str(self.root / "AirDrop"))

    def test_bar(self):
        config = json.loads((DOT / ".config/waybar/config").read_text())
        right = config["modules-right"]
        self.assertEqual(right.count("custom/airdrop"), 1)
        self.assertEqual(right[right.index("bluetooth")-1], "custom/airdrop")
        module = config["custom/airdrop"]
        self.assertEqual(module["on-click"], "obsidian-airdrop toggle")
        self.assertEqual(module["on-click-right"], "obsidian-airdrop open")


if __name__ == "__main__":
    unittest.main()

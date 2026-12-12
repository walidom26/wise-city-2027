#!/usr/bin/env python3
"""Regression tests for the generated LiveKit GDExtension configuration."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.fetch_godot_livekit import enforce_non_reloadable  # noqa: E402


class LiveKitExtensionConfigTests(unittest.TestCase):
    def test_downloaded_release_is_explicitly_non_reloadable(self):
        extension_file = ROOT / "addons/godot-livekit/godot-livekit.gdextension"
        self.assertTrue(extension_file.is_file(), "Run tools/fetch_godot_livekit.py before this CI test")
        contents = extension_file.read_text(encoding="utf-8")
        configuration = contents.split("[configuration]", 1)[1].split("[libraries]", 1)[0]
        self.assertEqual(configuration.count("reloadable = false"), 1)
        self.assertNotIn("reloadable = true", configuration)

    def test_existing_true_setting_is_disabled_and_update_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            extension_file = Path(temporary_directory) / "livekit.gdextension"
            extension_file.write_text(
                "[configuration]\nentry_symbol = \"init\"\nreloadable = true\n\n[libraries]\n",
                encoding="utf-8",
            )

            enforce_non_reloadable(extension_file)
            enforce_non_reloadable(extension_file)

            contents = extension_file.read_text(encoding="utf-8")
            self.assertEqual(contents.count("reloadable = false"), 1)
            self.assertNotIn("reloadable = true", contents)

    def test_missing_setting_is_added_to_configuration_section(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            extension_file = Path(temporary_directory) / "livekit.gdextension"
            extension_file.write_text(
                "[configuration]\nentry_symbol = \"init\"\n\n[libraries]\nlinux.x86_64 = \"lib.so\"\n",
                encoding="utf-8",
            )

            enforce_non_reloadable(extension_file)

            contents = extension_file.read_text(encoding="utf-8")
            configuration = contents.split("[configuration]", 1)[1].split("[libraries]", 1)[0]
            self.assertIn("reloadable = false", configuration)

    def test_missing_configuration_section_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            extension_file = Path(temporary_directory) / "livekit.gdextension"
            extension_file.write_text("[libraries]\n", encoding="utf-8")

            with self.assertRaises(SystemExit):
                enforce_non_reloadable(extension_file)


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Guard the Android export profile against duplicate source-model payloads."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PRESET = ROOT / "export_presets.cfg"
SOURCE_EXTENSIONS = ("fbx", "obj", "blend", "blend1", "dae")


class AndroidExportProfileTests(unittest.TestCase):
    def test_android_preset_excludes_editor_source_model_formats(self):
        source = PRESET.read_text(encoding="utf-8")
        preset = source.split("[preset.0]", 1)[1].split("[preset.0.options]", 1)[0]
        match = re.search(r'^exclude_filter="([^"]*)"$', preset, re.MULTILINE)
        self.assertIsNotNone(match, "Android export must declare explicit source-model exclusions")
        excluded = set(match.group(1).split(","))
        for extension in SOURCE_EXTENSIONS:
            self.assertIn(f"*.{extension}", excluded)

    def test_submitted_source_archives_are_excluded_from_godot_import_and_export(self):
        marker = ROOT / "assets/models/submitted_materials/.gdignore"
        self.assertTrue(marker.is_file(), "Raw submitted source packs must stay in Git but be excluded from Godot import/export")
        self.assertTrue(marker.read_text(encoding="utf-8").strip())

    def test_runtime_resources_do_not_reference_excluded_source_files(self):
        pattern = re.compile(r'res://[^"\s]+\.(?:fbx|obj|blend1?|dae)(?:[?#][^"\s]*)?', re.IGNORECASE)
        checked = (".gd", ".tscn", ".tres", ".godot", ".cfg")
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in checked:
                continue
            if ".git" in path.parts or ".godot" in path.parts:
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if pattern.search(content):
                offenders.append(str(path.relative_to(ROOT)))
        self.assertEqual(offenders, [], f"Runtime files directly reference excluded source models: {offenders}")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Regression checks for world ambience wiring and runtime startup integration."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WorldIntegrationTests(unittest.TestCase):
    def test_world_ambience_is_attached_to_the_live_main_scene(self):
        main = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")
        scene = (ROOT / "scenes/main.tscn").read_text(encoding="utf-8")
        self.assertIn('run/main_scene="res://scenes/bootstrap.tscn"', (ROOT / "project.godot").read_text(encoding="utf-8"))
        self.assertIn('const WORLD_AUDIO_SCRIPT = preload("res://scripts/systems/world_audio.gd")', main)
        self.assertIn('world_audio = WORLD_AUDIO_SCRIPT.new()', main)
        self.assertIn('world_audio.name = "WorldAudio"', main)
        self.assertIn('add_child(world_audio)', main)
        self.assertIn('scripts/main.gd', scene)

    def test_world_ambience_loops_at_background_level(self):
        audio = (ROOT / "scripts/systems/world_audio.gd").read_text(encoding="utf-8")
        self.assertIn('res://assets/audio/world/city_ambience_loop.wav', audio)
        self.assertIn('AudioStreamWAV.LOOP_FORWARD', audio)
        self.assertIn('loop_stream.loop_mode = AudioStreamWAV.LOOP_FORWARD', audio)
        self.assertIn('_player.play()', audio)
        self.assertIn('const DAY_VOLUME_DB := -25.0', audio)
        self.assertIn('_player.volume_db = DAY_VOLUME_DB', audio)

    def test_ambience_audio_source_exists(self):
        self.assertTrue((ROOT / "assets/audio/world/city_ambience_loop.wav").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)

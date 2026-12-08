"""Regression tests for Android ETC2 texture import optimization."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.optimize_mobile_texture_imports import optimize_import_text, optimize_tree


class MobileTextureImportTests(unittest.TestCase):
    def test_texture_import_switches_to_vram_and_keeps_mipmaps(self):
        source = '''[remap]
importer="texture"
type="CompressedTexture2D"

[params]
compress/mode=0
compress/high_quality=true
mipmaps/generate=false
'''
        result, changed = optimize_import_text(source)
        self.assertTrue(changed)
        self.assertIn("compress/mode=2", result)
        self.assertIn("compress/high_quality=false", result)
        self.assertIn("mipmaps/generate=true", result)

    def test_non_texture_importer_is_unchanged(self):
        source = '''[remap]
importer="scene"
type="PackedScene"

[params]
compress/mode=0
'''
        result, changed = optimize_import_text(source)
        self.assertFalse(changed)
        self.assertEqual(result, source)

    def test_already_optimized_texture_is_idempotent(self):
        source = '''[remap]
importer="texture"
type="CompressedTexture2D"

[params]
compress/mode=2
compress/high_quality=false
mipmaps/generate=true
'''
        result, changed = optimize_import_text(source)
        self.assertFalse(changed)
        self.assertEqual(result, source)

    def test_tree_only_updates_texture_import_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            texture = root / "brick.jpg.import"
            mesh = root / "building.glb.import"
            texture.write_text('[remap]\nimporter="texture"\n[params]\ncompress/mode=0\nmipmaps/generate=false\n', encoding="utf-8")
            mesh.write_text('[remap]\nimporter="scene"\n[params]\ncompress/mode=0\n', encoding="utf-8")
            scanned, changed = optimize_tree(root)
            self.assertEqual((scanned, changed), (1, 1))
            self.assertIn("compress/mode=2", texture.read_text(encoding="utf-8"))
            self.assertIn("compress/mode=0", mesh.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

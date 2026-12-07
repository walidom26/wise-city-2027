"""Offline regression tests for the pinned CC0 animation importer."""
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import fetch_cc0_animations as importer


def make_zip(entries):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, payload in entries:
            archive.writestr(name, payload)
    return stream.getvalue()


class AnimationImporterTests(unittest.TestCase):
    def test_extracts_only_valid_glb_and_writes_provenance(self):
        payload = b"glTF" + b"\x02\x00\x00\x00" + (20).to_bytes(4, "little") + b"12345678"
        archive = make_zip([
            ("pack/idle.glb", payload),
            ("pack/readme.txt", b"not a model"),
        ])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            destination = root / "assets" / "animations" / "kinemiq_cc0"
            with patch.object(importer, "ROOT", root), patch.object(importer, "DEST", destination), patch.object(importer, "fetch_archive", return_value=archive):
                manifest = importer.install()
            self.assertEqual(manifest["asset_count"], 1)
            self.assertTrue((destination / "idle.glb").is_file())
            self.assertTrue((destination / "LICENSE_CC0.txt").is_file())
            self.assertEqual(manifest["license"], "CC0-1.0")
            self.assertIn("pending_rig_compatibility", manifest["integration_status"])

    def test_import_is_idempotent_for_the_same_pinned_payload(self):
        payload = b"glTF" + b"\x02\x00\x00\x00" + (20).to_bytes(4, "little") + b"12345678"
        archive = make_zip([("pack/idle.glb", payload)])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            destination = root / "assets" / "animations" / "kinemiq_cc0"
            with patch.object(importer, "ROOT", root), patch.object(importer, "DEST", destination), patch.object(importer, "fetch_archive", return_value=archive):
                first = importer.install()
                second = importer.install()
            self.assertEqual(first["assets"][0]["sha256"], second["assets"][0]["sha256"])
            self.assertEqual(second["asset_count"], 1)

    def test_replaces_unhydrated_lfs_pointer_with_verified_payload(self):
        payload = b"glTF" + b"\x02\x00\x00\x00" + (20).to_bytes(4, "little") + b"12345678"
        archive = make_zip([("pack/idle.glb", payload)])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            destination = root / "assets" / "animations" / "kinemiq_cc0"
            destination.mkdir(parents=True)
            (destination / "idle.glb").write_text(
                "version https://git-lfs.github.com/spec/v1\n"
                "oid sha256:" + "0" * 64 + "\nsize 20\n",
                encoding="utf-8",
            )
            with patch.object(importer, "ROOT", root), patch.object(importer, "DEST", destination), patch.object(importer, "fetch_archive", return_value=archive):
                importer.install()
            self.assertEqual((destination / "idle.glb").read_bytes(), payload)

    def test_rejects_path_traversal_before_extracting(self):
        payload = b"glTF" + b"\x02\x00\x00\x00" + (20).to_bytes(4, "little") + b"12345678"
        archive = make_zip([("../escape.glb", payload)])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            destination = root / "assets" / "animations" / "kinemiq_cc0"
            with patch.object(importer, "ROOT", root), patch.object(importer, "DEST", destination), patch.object(importer, "fetch_archive", return_value=archive):
                with self.assertRaisesRegex(RuntimeError, "Unsafe archive path"):
                    importer.install()
            self.assertFalse((root / "escape.glb").exists())

    def test_rejects_non_glb_payload(self):
        archive = make_zip([("broken.glb", b"not a glb payload")])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            destination = root / "assets" / "animations" / "kinemiq_cc0"
            with patch.object(importer, "ROOT", root), patch.object(importer, "DEST", destination), patch.object(importer, "fetch_archive", return_value=archive):
                with self.assertRaisesRegex(RuntimeError, "Invalid animation payload|Invalid GLB header/length"):
                    importer.install()


if __name__ == "__main__":
    unittest.main(verbosity=2)

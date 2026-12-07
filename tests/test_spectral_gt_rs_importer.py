#!/usr/bin/env python3
"""Unit tests for the pinned Spectral GT RS importer."""
import json
import struct
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.fetch_spectral_gt_rs import git_blob_sha1, parse_glb, REQUIRED_ANIMATIONS


def make_glb():
    document = {
        "asset": {"version": "2.0"},
        "nodes": [{} for _ in range(101)],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]} for _ in range(51)],
        "accessors": [{"count": 30000}],
        "animations": [{"name": name} for name in sorted(REQUIRED_ANIMATIONS)],
    }
    chunk = json.dumps(document, separators=(",", ":")).encode("utf-8")
    chunk += b" " * ((4 - len(chunk) % 4) % 4)
    total = 12 + 8 + len(chunk)
    return b"glTF" + struct.pack("<II", 2, total) + struct.pack("<II", len(chunk), 0x4E4F534A) + chunk


class SpectralGtRsImporterTests(unittest.TestCase):
    def test_git_blob_sha1_uses_git_object_header(self):
        self.assertEqual(git_blob_sha1(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_parses_glb_and_requires_all_four_animation_clips(self):
        metadata = parse_glb(make_glb())
        self.assertEqual(metadata["mesh_count"], 51)
        self.assertEqual(metadata["node_count"], 101)
        self.assertEqual(set(metadata["animations"]), REQUIRED_ANIMATIONS)

    def test_rejects_wrong_declared_length(self):
        payload = make_glb()
        broken = payload[:8] + struct.pack("<I", len(payload) + 4) + payload[12:]
        with self.assertRaisesRegex(ValueError, "declared payload length"):
            parse_glb(broken)

    def test_rejects_missing_animation_clip(self):
        payload = make_glb()
        document_length = struct.unpack("<I", payload[12:16])[0]
        document = json.loads(payload[20:20 + document_length].rstrip(b" "))
        document["animations"].pop()
        chunk = json.dumps(document, separators=(",", ":")).encode("utf-8")
        chunk += b" " * ((4 - len(chunk) % 4) % 4)
        total = 12 + 8 + len(chunk)
        broken = b"glTF" + struct.pack("<II", 2, total) + struct.pack("<II", len(chunk), 0x4E4F534A) + chunk
        with self.assertRaisesRegex(ValueError, "animation clips are missing"):
            parse_glb(broken)


if __name__ == "__main__":
    unittest.main(verbosity=2)

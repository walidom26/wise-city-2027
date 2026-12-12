import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AndroidBuildWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = (ROOT / ".github/workflows/android-build.yml").read_text(encoding="utf-8")

    def test_template_version_marker_matches_godot_full_version_identifier(self):
        version_identifier = "4.7.2.stable.official.ed1daf0bf"
        self.assertIn(f"printf '%s\\n' '{version_identifier}' > android/.build_version", self.workflow)
        self.assertIn(f"grep -qx '{version_identifier}' android/.build_version", self.workflow)
        self.assertNotIn("android/build/version.txt", self.workflow)

    def test_gradle_template_files_are_verified_before_export(self):
        self.assertIn("test -f android/build/build.gradle", self.workflow)
        self.assertIn("test -f android/build/gradlew", self.workflow)
        self.assertIn("test -s android/.build_version", self.workflow)


if __name__ == "__main__":
    unittest.main(verbosity=2)

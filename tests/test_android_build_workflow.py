import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AndroidBuildWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = (ROOT / ".github/workflows/android-build.yml").read_text(encoding="utf-8")

    def test_template_version_marker_uses_a_real_newline(self):
        self.assertIn("printf '%s\\n' '4.7.2.stable' > android/build/version.txt", self.workflow)
        self.assertNotIn("printf '4.7.2.stable\\\\n'", self.workflow)
        self.assertIn("grep -qx '4.7.2.stable' android/build/version.txt", self.workflow)

    def test_gradle_template_files_are_verified_before_export(self):
        self.assertIn("test -f android/build/build.gradle", self.workflow)
        self.assertIn("test -f android/build/gradlew", self.workflow)
        self.assertIn("test -s android/build/version.txt", self.workflow)


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Production configuration must reject SQLite before opening the database."""
from __future__ import annotations

import os
import subprocess
import sys
import unittest


class ProductionDatabaseGuardTests(unittest.TestCase):
    def test_production_sqlite_configuration_fails_closed(self):
        env = os.environ.copy()
        env.update({
            "APP_ENV": "production",
            "DATABASE_URL": "sqlite:///./must_not_be_used.db",
            "JWT_SECRET": "test-secret-long-enough-for-production-guard-test",
        })
        result = subprocess.run(
            [sys.executable, "-c", "import app.main"],
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=20,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(
            "Production requires PostgreSQL DATABASE_URL; SQLite is development-only",
            result.stdout,
        )


if __name__ == "__main__":
    unittest.main()

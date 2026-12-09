"""Production cluster presence must never silently degrade to process-local state."""
from __future__ import annotations

import os
import subprocess
import sys
import unittest


class ProductionClusterGuardTests(unittest.TestCase):
    def _run_import(self, **overrides):
        env = os.environ.copy()
        env.update({
            "PYTHONPATH": os.pathsep.join(filter(None, [os.path.abspath("backend"), env.get("PYTHONPATH", "")])),
            "APP_ENV": "production",
            "DATABASE_URL": "postgresql://unused:unused@127.0.0.1:5432/unused",
            "JWT_SECRET": "production-guard-test-secret-at-least-32-chars",
        })
        env.pop("REDIS_URL", None)
        env.update(overrides)
        return subprocess.run(
            [sys.executable, "-c", "from app.cluster_registry import ClusterRegistry; ClusterRegistry()"],
            cwd=os.path.abspath("."),
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
            check=False,
        )

    def test_production_requires_redis_url(self):
        result = self._run_import()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("Production requires REDIS_URL", result.stdout)

    def test_production_rejects_unreachable_redis(self):
        result = self._run_import(REDIS_URL="redis://127.0.0.1:1/0")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("Production Redis is unavailable", result.stdout)


if __name__ == "__main__":
    unittest.main()

"""Run backend checks with fresh application state and database per legacy module.

The repository contains a mix of pytest functions and older assertion scripts whose
checks execute at module import time. Collecting all of them in one pytest process
shares the FastAPI app's in-memory login limiter and can produce false 429 failures.
This runner executes every check in a child process, using pytest only where the file
actually defines pytest test functions. Load-generation scripts are deliberately excluded.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path
import subprocess
import sys
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TEST_DIR = Path(__file__).resolve().parent
EXCLUDED = {"multiplayer_load.py", "multiplayer_800_load.py", "run_suite.py", "conftest.py"}
TIMEOUT_SECONDS = 360


def has_pytest_functions(path: Path) -> bool:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeError):
        return False
    return any(
        isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
        for node in ast.walk(tree)
    )


def scripts() -> list[Path]:
    return sorted(
        (path for path in TEST_DIR.glob("*.py") if path.name not in EXCLUDED),
        key=lambda path: path.name,
    )


def run_one(path: Path) -> tuple[bool, str]:
    is_pytest = has_pytest_functions(path)
    command = (
        [sys.executable, "-u", "-m", "pytest", "-q", str(path)]
        if is_pytest
        else [sys.executable, "-u", str(path)]
    )
    with tempfile.TemporaryDirectory(prefix="wise-city-backend-test-") as temp_dir:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PROJECT_ROOT / "backend") + os.pathsep + env.get("PYTHONPATH", "")
        env["DATABASE_URL"] = "sqlite:///" + str(Path(temp_dir) / "isolated.db")
        env["APP_ENV"] = "test"
        env["JWT_SECRET"] = "test-only-isolated-runner-secret-not-for-production"
        try:
            result = subprocess.run(
                command,
                cwd=PROJECT_ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            output = exc.stdout or ""
            if isinstance(output, bytes):
                output = output.decode("utf-8", errors="replace")
            return False, f"Timed out after {TIMEOUT_SECONDS}s\n{output}"
    label = "pytest" if is_pytest else "script"
    return result.returncode == 0, f"[{label}] exit={result.returncode}\n{result.stdout}"


def main() -> int:
    checks = scripts()
    if not checks:
        print("ERROR: no backend checks found", file=sys.stderr)
        return 2
    failures: list[str] = []
    print(f"Running {len(checks)} backend checks (one isolated process/database per file).")
    for path in checks:
        print(f"\n=== {path.name} ===", flush=True)
        passed, output = run_one(path)
        print(output.rstrip())
        if passed:
            print(f"RESULT: PASS {path.name}")
        else:
            print(f"RESULT: FAIL {path.name}")
            failures.append(path.name)
    print(f"\nBackend suite summary: {len(checks) - len(failures)}/{len(checks)} passed.")
    if failures:
        print("Failed checks: " + ", ".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

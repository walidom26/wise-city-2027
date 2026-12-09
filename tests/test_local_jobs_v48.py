from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")
JOBS = (ROOT / "scripts/systems/jobs_system.gd").read_text(encoding="utf-8")

required = [
    'const JOBS_SYSTEM = preload("res://scripts/systems/jobs_system.gd")',
    'func _start_local_job(',
    'func _complete_local_job_if_ready(',
    '"job_delivery"',
    '"job_taxi"',
    '"job_mechanic"',
    '"job_trucker"',
]
for item in required:
    assert item in MAIN, f"missing local job integration: {item}"
for item in ['"delivery"', '"taxi"', '"mechanic"', '"trucker"', 'calculate_reward']:
    assert item in JOBS, f"missing job definition: {item}"
print("PASS: V48 local civil jobs are wired to the shared reward system")

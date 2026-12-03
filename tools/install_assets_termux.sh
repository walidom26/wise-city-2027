#!/data/data/com.termux/files/usr/bin/bash
# WISE CITY RP — install the pinned free asset packs directly on Android/Termux.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[WISE-ASSETS] Python 3 is required. Install it with: pkg install python"
  exit 2
fi

python3 - <<'PY'
import shutil
import sys
if sys.version_info < (3, 10):
    raise SystemExit("[WISE-ASSETS] Python 3.10 or newer is required.")
free = shutil.disk_usage(".").free
required = 250 * 1024 * 1024
print(f"[WISE-ASSETS] Free storage: {free / (1024 * 1024):.0f} MiB")
if free < required:
    raise SystemExit("[WISE-ASSETS] At least 250 MiB free storage is required.")
PY

echo "[WISE-ASSETS] 1/3 — Downloading checksum-pinned CC0 humanoid animations..."
python3 tools/fetch_cc0_animations.py

echo "[WISE-ASSETS] 2/3 — Downloading 48 licensed character, worker and medical GLBs..."
python3 tools/fetch_vinish_cc_by_packs.py

echo "[WISE-ASSETS] 3/3 — Downloading eight CC0 PBR material sets..."
python3 tools/fetch_polyhaven_pbr.py

echo "[WISE-ASSETS] Auditing downloaded files and Git-LFS payloads..."
python3 tools/asset_readiness_audit.py --output build/asset_readiness_report.json

echo "[WISE-ASSETS] Asset downloads completed. Open the project in Godot on Android and allow resource import to finish."
echo "[WISE-ASSETS] Note: this installs files; it does not prove animation retargeting, scene appearance or Android runtime performance."

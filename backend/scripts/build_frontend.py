"""Build the frontend for one feature preset, like scripts/start-demo.ps1 does, without a new window.

Sets NEXT_PUBLIC_APP_PROFILE=demo and NEXT_PUBLIC_FEATURE_PRESET=<preset> for the build
process only (frontend/.env.local is not read or changed by this script), runs
`npm run build` in frontend/, and writes the preset marker start-demo.ps1 checks.

Usage, from the repo root:
    backend/.venv/Scripts/python -I backend/scripts/build_frontend.py --preset round1
    backend/.venv/Scripts/python -I backend/scripts/build_frontend.py --preset round2
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser()
    parser.add_argument("--preset", choices=("round1", "round2"), required=True)
    args = parser.parse_args()

    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if npm is None:
        print("npm not found on PATH")
        return 1
    env = dict(os.environ, NEXT_PUBLIC_APP_PROFILE="demo", NEXT_PUBLIC_FEATURE_PRESET=args.preset)
    result = subprocess.run([npm, "run", "build"], cwd=FRONTEND, env=env, check=False)  # noqa: S603
    if result.returncode != 0:
        print(f"build for {args.preset} failed (exit {result.returncode})")
        return result.returncode
    (FRONTEND / ".next" / "enigmadoc-preset.txt").write_text(args.preset + "\n", encoding="ascii")
    print(f"build for {args.preset}: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

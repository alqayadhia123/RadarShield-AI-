"""Run all maintained offline RadarShield-AI demonstration and benchmark scripts."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = (
    "run_demo.py",
    "run_research_benchmark.py",
    "run_resilience_benchmark.py",
    "run_composite_benchmark.py",
)


def main() -> int:
    """Execute each maintained example in order and stop on first failure."""
    for script in SCRIPTS:
        path = ROOT / "examples" / script
        if not path.is_file():
            print(f"ERROR: required example not found: {path}", file=sys.stderr)
            return 2

        print(f"\n=== Running {script} ===", flush=True)
        result = subprocess.run(
            [sys.executable, str(path)],
            cwd=ROOT,
            check=False,
        )
        if result.returncode != 0:
            print(
                f"ERROR: {script} exited with status {result.returncode}",
                file=sys.stderr,
            )
            return result.returncode

    print("\nAll RadarShield-AI offline examples completed successfully.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

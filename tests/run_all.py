"""Run both suites, preserving failures from either suite."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    failed = []
    for script in ("acceptance.py", "test_sokoban.py"):
        print(f"Running {script}", flush=True)
        result = subprocess.run([sys.executable, "-B", f"tests/{script}"], cwd=ROOT)
        if result.returncode:
            failed.append(script)
    if failed:
        print("FAILED:", ", ".join(failed))
        return 1
    print("All tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

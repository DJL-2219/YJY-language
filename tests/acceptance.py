"""Run YJY scripts through a command-line interpreter, without importing it."""
import json
from pathlib import Path
import subprocess
import sys

CASES = Path(__file__).resolve().parent / "cases"


def check(path, command):
    header = path.read_text(encoding="utf-8-sig").splitlines()[0]
    if not header.startswith("# "):
        raise ValueError("missing test header")
    spec = json.loads(header[2:])
    if "stdout" not in spec or spec.keys() - {"stdin", "stdout", "line", "error"}:
        raise ValueError("invalid test fields")
    if ("line" in spec) != ("error" in spec):
        raise ValueError("line and error must appear together")
    result = subprocess.run(
        [*command, str(path)], input=spec.get("stdin", ""), capture_output=True,
        encoding="utf-8", timeout=5,
    )
    expected_error = ""
    if "error" in spec:
        expected_error = f"第 {spec['line']} 行：{spec['error']}\n"
    failures = []
    for key, expected, actual in [
        ("exit", int(bool(expected_error)), result.returncode),
        ("stdout", spec["stdout"], result.stdout),
        ("stderr", expected_error, result.stderr),
    ]:
        if expected != actual:
            failures.append(f"{key}: expected {expected!r}, got {actual!r}")
    return ", ".join(failures)


def main(command):
    passed = total = 0
    for group in ("syntax", "F1", "F2", "F3", "F4", "F5", "F6"):
        paths = sorted((CASES / group).glob("*.yjy"))
        if not paths:
            print(f"Missing tests in {group}")
            return 1
        successes = 0
        for path in paths:
            try:
                failure = check(path, command)
            except (OSError, ValueError, IndexError, TypeError, subprocess.TimeoutExpired) as error:
                failure = repr(error)
            if failure:
                print(f"FAIL {group}/{path.name}: {failure}")
            else:
                successes += 1
        print(f"  {group}: {successes}/{len(paths)}")
        passed += successes
        total += len(paths)
    print(f"YJY black-box: {passed}/{total} passed")
    return int(passed != total)


if __name__ == "__main__":
    command = sys.argv[1:] or [sys.executable, "-B", str(CASES.parents[1] / "yjy.py")]
    sys.exit(main(command))

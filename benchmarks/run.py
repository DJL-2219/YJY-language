"""Run paired end-to-end measurements. Only publish verified samples."""
import csv
from datetime import datetime
import math
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SIZES = {"sum": 50000, "fib": 19, "prime": 3000, "sort": 130, "records": 12000}
ROUNDS = 8


def oracle(task, n):
    if task == "sum":
        return [n * (n + 1) // 2]
    if task == "fib":
        a, b = 0, 1
        for _ in range(n):
            a, b = b, a + b
        return [a]
    if task == "prime":
        primes = set(range(2, n + 1))
        for i in range(2, math.isqrt(n) + 1):
            primes.difference_update(range(i*i, n + 1, i))
        return [len(primes)]
    if task == "sort":
        return list(range(1, n + 1))
    if task == "records":
        return [sum((i % 101) * (1 + i % 5) for i in range(n))]
    raise ValueError(task)


def measure(task, n, lang):
    cmd = [sys.executable, "-B"]
    if lang == "yjy":
        cmd.append("yjy.py")
    cmd.append(f"benchmarks/{task}.{lang}")
    expected = "".join(f"{x}\n" for x in oracle(task, n))
    data = f"{n}\n"
    start = perf_counter_ns()
    result = subprocess.run(cmd, cwd=ROOT, input=data, capture_output=True,
                            encoding="utf-8", timeout=60)
    elapsed = perf_counter_ns() - start
    if result.returncode or result.stderr or result.stdout != expected:
        raise RuntimeError(f"{cmd} n={n}: exit {result.returncode}, "
                           f"{result.stderr!r}, expected {expected!r}, got {result.stdout!r}")
    return elapsed


def main():
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    rows = []
    for task, n in SIZES.items():
        for size in (0, 1, 7, n):
            for lang in ("yjy", "py"):
                measure(task, size, lang)
        print(task, "checks and warm-up OK", flush=True)
    for r in range(1, ROUNDS + 1):
        order = ("yjy", "py") if r % 2 else ("py", "yjy")
        for task, n in SIZES.items():
            for lang in order:
                ns = measure(task, n, lang)
                rows.append((task, n, r, lang, ns, timestamp, platform.python_version()))
        print(f"Round {r}/{ROUNDS}", flush=True)
    with (HERE / "samples.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["task", "n", "round", "lang", "ns", "started", "python"])
        writer.writerows(rows)
    subprocess.run([sys.executable, "-B", "summary.py"], cwd=HERE, check=True)


if __name__ == "__main__":
    main()

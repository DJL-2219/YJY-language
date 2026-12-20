"""Summarize the saved raw samples without rerunning the benchmarks."""
import csv
from pathlib import Path
from statistics import median

with Path(__file__).with_name("samples.csv").open(encoding="utf8") as f:
    rows = list(csv.DictReader(f))
print("task n | YJY median [min,max] ms | Python median [min,max] ms | ratio")
for task in dict.fromkeys(row["task"] for row in rows):
    data = [row for row in rows if row["task"] == task]
    print(task, data[0]["n"], end=" ")
    times = []
    for lang in ("yjy", "py"):
        values = [int(row["ns"]) / 1e6 for row in data if row["lang"] == lang]
        times.append(median(values))
        print(f"| {median(values):.3f} [{min(values):.3f},{max(values):.3f}]", end=" ")
    print(f"| {times[0]/times[1]:.2f}x")

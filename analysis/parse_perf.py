#!/usr/bin/env python3

import csv
import glob
import statistics
from pathlib import Path


def parse_perf_file(path):
    data = {}

    with open(path) as f:
        for row in csv.reader(f):
            if len(row) < 3:
                continue

            value = row[0].strip()
            event = row[2].strip()

            try:
                value = float(value)
            except ValueError:
                continue

            data[event] = value
    
    if "duration_time" in data:
        data["elapsed-seconds"] = data["duration_time"] / 1e9

    if "instructions" in data and "cycles" in data:
        data["IPC"] = data["instructions"] / data["cycles"]

    if "cache-misses" in data and "cache-references" in data:
        data["cache-miss-rate"] = (
            data["cache-misses"] / data["cache-references"]
        )

    return data


def summarize(directory):
    runs = [
        parse_perf_file(f)
        for f in sorted(glob.glob(f"{directory}/run_*.csv"))
    ]

    metrics = [
        "elapsed-seconds",
        "task-clock",
        "context-switches",
        "cpu-migrations",
        "cycles",
        "instructions",
        "IPC",
        "cache-references",
        "cache-misses",
        "cache-miss-rate",
    ]

    result = {}

    for metric in metrics:
        values = [r[metric] for r in runs if metric in r]

        if values:
            result[metric] = (
                statistics.mean(values),
                statistics.stdev(values) if len(values) > 1 else 0,
            )

    return result


linux = summarize("results/raw/linux")
scx = summarize("results/raw/scx_simple")

print(f"{'Metric':<22} {'Linux':>20} {'scx_simple':>20}")
print("-" * 66)

for metric in linux:
    lm, ls = linux[metric]
    sm, ss = scx.get(metric, (float("nan"), float("nan")))

    print(
        f"{metric:<22} "
        f"{lm:>12.3f} ± {ls:<7.3f} "
        f"{sm:>12.3f} ± {ss:<7.3f}"
    )

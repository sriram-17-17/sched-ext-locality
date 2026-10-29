#!/usr/bin/env python3

import csv
import glob
import statistics


METRICS = [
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

    if "instructions" in data and "cycles" in data and data["cycles"] != 0:
        data["IPC"] = data["instructions"] / data["cycles"]

    if (
        "cache-misses" in data
        and "cache-references" in data
        and data["cache-references"] != 0
    ):
        data["cache-miss-rate"] = (
            data["cache-misses"] / data["cache-references"]
        )

    return data


def summarize(directory):
    files = sorted(glob.glob(f"{directory}/run_*.csv"))

    if not files:
        print(f"WARNING: no runs found in {directory}")
        return {}

    runs = [parse_perf_file(f) for f in files]

    result = {}

    for metric in METRICS:
        values = [r[metric] for r in runs if metric in r]

        if not values:
            continue

        mean = statistics.mean(values)
        stdev = statistics.stdev(values) if len(values) > 1 else 0.0

        result[metric] = (mean, stdev)

    return result


def print_table(title, linux, simple, topology):
    print()
    print(title)

    print(
        f"{'Metric':<22}"
        f"{'Linux':>24}"
        f"{'scx_simple':>24}"
        f"{'scx_topology':>24}"
    )

    print("-" * 94)

    for metric in METRICS:
        if metric not in linux:
            continue

        lm, ls = linux.get(metric, (float("nan"), float("nan")))
        sm, ss = simple.get(metric, (float("nan"), float("nan")))
        tm, ts = topology.get(metric, (float("nan"), float("nan")))

        print(
            f"{metric:<22}"
            f"{lm:>12.3f} ± {ls:<8.3f}"
            f"{sm:>12.3f} ± {ss:<8.3f}"
            f"{tm:>12.3f} ± {ts:<8.3f}"
        )


def main():
    # Cache / memory-heavy workload
    linux_cache = summarize("results/raw/linux")
    simple_cache = summarize("results/raw/scx_simple")
    topology_cache = summarize("results/raw/scx_topology")

    # Compute-heavy workload
    linux_compute = summarize("results/raw/linux_compute")
    simple_compute = summarize("results/raw/scx_simple_compute")
    topology_compute = summarize("results/raw/scx_topology_compute")

    print_table(
        "CACHE WORKLOAD",
        linux_cache,
        simple_cache,
        topology_cache,
    )

    print_table(
        "COMPUTE WORKLOAD",
        linux_compute,
        simple_compute,
        topology_compute,
    )


if __name__ == "__main__":
    main()
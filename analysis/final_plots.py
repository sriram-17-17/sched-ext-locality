
import csv
import statistics as st
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

schedulers = ["linux", "simple", "topology", "balanced"]
summary = {}

for workload in ("cache", "compute"):
    for threads in (8, 16):
        for scheduler in schedulers:
            folder = ROOT / "results" / "raw" / (
                f"expB_{scheduler}_{workload}_t{threads}"
            )
            files = sorted(folder.glob("run_*.csv"))
            assert len(files) == 5, f"Expected 5 runs: {folder}"

            runtimes = []
            migrations = []

            for file in files:
                counters = {}
                with file.open() as f:
                    for row in csv.reader(f):
                        if len(row) >= 3:
                            try:
                                counters[row[2].strip()] = float(row[0])
                            except ValueError:
                                pass

                runtimes.append(counters["duration_time"] / 1e9)
                migrations.append(counters["cpu-migrations"])

            summary[workload, threads, scheduler] = {
                "runtime": (st.mean(runtimes), st.stdev(runtimes)),
                "migrations": (st.mean(migrations), st.stdev(migrations)),
            }

for workload in ("cache", "compute"):
    fig, ax = plt.subplots(figsize=(8, 5))
    x = list(range(4))

    for threads, offset in [(8, -0.2), (16, 0.2)]:
        vals = [
            summary[workload, threads, s]["runtime"]
            for s in schedulers
        ]
        ax.bar(
            [i + offset for i in x],
            [v[0] for v in vals],
            width=0.38,
            yerr=[v[1] for v in vals],
            capsize=4,
            label=f"{threads} threads",
        )

    ax.set_xticks(x, schedulers)
    ax.set_ylabel("Execution time (seconds)")
    ax.set_title(f"{workload.capitalize()} workload: mean ± SD")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / f"{workload}_runtime.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    vals = [
        summary[workload, 16, s]["migrations"]
        for s in schedulers
    ]
    ax.bar(
        schedulers,
        [v[0] for v in vals],
        yerr=[v[1] for v in vals],
        capsize=4,
    )
    ax.set_ylabel("CPU migrations")
    ax.set_title(f"{workload.capitalize()}: 16-thread migrations")
    fig.tight_layout()
    fig.savefig(OUT / f"{workload}_migrations.png", dpi=180)
    plt.close(fig)

print("Generated figures in", OUT)

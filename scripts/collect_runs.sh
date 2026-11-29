#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

LABEL="${1:?usage: collect_runs.sh <label> [runs] [workload]}"
RUNS="${2:-10}"
WORKLOAD="${3:-cache}"
THREADS="${4:-8}"

PARANOID=$(cat /proc/sys/kernel/perf_event_paranoid)
if (( PARANOID > 0 )); then
    echo "ERROR: kernel.perf_event_paranoid=$PARANOID"
    echo "Run: sudo sysctl -w kernel.perf_event_paranoid=0"
    exit 1
fi

if [[ "$WORKLOAD" == "cache" ]]; then
    CMD=("$ROOT_DIR/build/cache_walk" "$THREADS" 4 5000)
elif [[ "$WORKLOAD" == "compute" ]]; then
    CMD=("$ROOT_DIR/build/compute" "$THREADS" 300000000)
elif [[ "$WORKLOAD" == "wakeup" ]]; then
    CMD=("$ROOT_DIR/build/wakeup_load" "$THREADS" 8)
else
    echo "Unknown workload: $WORKLOAD"
    exit 1
fi

OUT="$ROOT_DIR/results/raw/$LABEL"
if [[ -e "$OUT/run_1.csv" ]]; then
    echo "ERROR: Results already exist: $OUT" >&2
    exit 1
fi
mkdir -p "$OUT"

for i in $(seq 1 "$RUNS"); do
    echo "[$LABEL] run $i/$RUNS"

    perf stat \
        -x, \
        -o "$OUT/run_${i}.csv" \
        -e duration_time,task-clock,context-switches,cpu-migrations,cycles,instructions,cache-references,cache-misses \
        "${CMD[@]}"

    sleep 1
done
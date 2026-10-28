#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

LABEL="${1:?usage: collect_runs.sh <label> [runs]}"
RUNS="${2:-10}"

THREADS=8
WORKING_SET_MB=4
ITERATIONS=5000

OUT="$ROOT_DIR/results/raw/$LABEL"
mkdir -p "$OUT"

for i in $(seq 1 "$RUNS"); do
    echo "[$LABEL] run $i/$RUNS"

    perf stat \
        -x, \
        -o "$OUT/run_${i}.csv" \
        -e duration_time,task-clock,context-switches,cpu-migrations,cycles,instructions,cache-references,cache-misses \
        "$ROOT_DIR/build/cache_walk" \
        "$THREADS" \
        "$WORKING_SET_MB" \
        "$ITERATIONS"

    sleep 1
done

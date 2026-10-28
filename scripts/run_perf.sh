#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

THREADS="${1:-8}"
WORKING_SET_MB="${2:-4}"
ITERATIONS="${3:-100}"

perf stat \
    -e duration_time,task-clock,context-switches,cpu-migrations,cycles,instructions,cache-references,cache-misses \
    "$ROOT_DIR/build/cache_walk" \
    "$THREADS" \
    "$WORKING_SET_MB" \
    "$ITERATIONS"

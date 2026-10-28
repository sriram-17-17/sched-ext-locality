# sched-ext-locality

A topology-aware Linux CPU scheduler built using `sched_ext`/eBPF.

## Problem

CPU scheduling must balance competing goals:

- preserving task locality and reducing migrations,
- avoiding contention between SMT siblings,
- keeping CPUs well balanced.

This project studies whether topology-aware CPU placement can reduce costly
cross-core migrations and improve performance without sacrificing load balance.

## Target policy

The scheduler will evolve through:

1. Linux default scheduler
2. `scx_simple`
3. migration-aware scheduling
4. physical-core / SMT-aware placement
5. topology-aware placement with load balancing

## Evaluation

Metrics include:

- wall-clock runtime
- CPU migrations
- context switches
- cycles
- instructions
- IPC
- cache references
- cache misses

The initial synthetic workload uses eight worker threads, each repeatedly
traversing a private 4 MiB working set.

## Machine

Development machine:

- AMD Ryzen 7 PRO 5850U
- 8 physical cores / 16 logical CPUs
- 2 SMT threads per core
- 16 MiB shared L3
- single NUMA node

See `configs/environment.txt` for the complete software environment.

## Build baseline

```bash
./scripts/build_baseline.sh
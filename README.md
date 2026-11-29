# Topology-Aware CPU Scheduling with Linux sched_ext

An experimental investigation of CPU wakeup placement, cache locality, and simultaneous multithreading (SMT) contention using Linux sched_ext and eBPF.

## Overview

Modern CPU schedulers must balance competing objectives: preserving task locality, avoiding resource contention, and maintaining throughput as system load increases.

Keeping a task on its previous CPU can preserve cache locality. However, placing a task on a different, fully idle physical core can avoid contention between SMT siblings.

This project investigates how these CPU-placement choices affect scheduling behavior and application performance under different workloads and contention levels.

The focus is on wakeup CPU placement rather than replacing the entire Linux scheduling algorithm.

## Hardware and Software

The experiments were conducted on:

- Processor: AMD Ryzen 7 PRO 5850U
- Physical cores: 8
- Logical CPUs: 16 (SMT2)
- Last-level cache: 16 MiB shared L3
- NUMA nodes: 1
- Operating system: Ubuntu 24.04
- Kernel: Linux 7.0.0-43-generic

Technologies used:

- C
- eBPF
- Linux sched_ext
- libbpf
- Clang and bpftool
- Linux perf
- Python and Matplotlib

## Scheduler Implementations

We evaluate four scheduling configurations.

### 1. Linux

The default Linux scheduler serves as our production reference.

### 2. scx_simple

A reference sched_ext scheduler using a shared dispatch queue and weighted virtual-time ordering.

CPU selection is delegated to the default sched_ext helper.

### 3. scx_topology

A modified scheduler implementing explicit CPU-placement preferences:

1. Reuse the previous CPU if it is idle.
2. Otherwise, select a completely idle physical core.
3. Otherwise, select any available idle logical CPU.
4. Otherwise, use the default CPU-selection helper.

This policy prioritizes previous-CPU locality while attempting to avoid SMT contention.

### 4. scx_balanced

Extends scx_topology with an additional placement preference:

1. Reuse the previous CPU if idle.
2. Select a completely idle physical core.
3. Select an idle SMT sibling of the previous CPU.
4. Select any available idle logical CPU.
5. Fall back to the default CPU-selection helper.

The additional SMT-sibling preference explores the potential benefit of preserving physical-core locality when no fully idle core is available.

The sibling mapping currently assumes the topology of the experimental machine and is not portable to arbitrary CPU architectures.

### Controlled Implementation Differences

All three custom schedulers retain the same shared dispatch queue, weighted virtual-time scheduling mechanism, and time-slice configuration.

Their primary difference is the CPU-selection policy.

This helps isolate the effects of wakeup placement.

## Research Questions

The project investigates three questions:

1. How do available CPU-placement opportunities change as runnable load increases?
2. Can topology-aware placement reduce CPU migrations and improve application performance?
3. How do the effects of scheduling policies differ between cache-intensive and compute-intensive workloads?

## Experiment A: CPU-Selection Behavior

### Objective

Determine how CPU-placement decisions change under increasing contention.

### Methodology

We instrumented scx_topology with per-CPU counters measuring:

- Previous-CPU selections
- Fully idle-core selections
- Any-idle-CPU selections
- Default-selection fallbacks

A wakeup-heavy benchmark was executed with 4, 8, 12, and 16 worker threads, using five runs per configuration.

Counter differences were measured around the benchmark batches.

### Results

| Threads | Previous CPU | Idle Core | Any Idle CPU | Fallback |
|---|---:|---:|---:|---:|
| 4 | 97.06% | 2.07% | 0.59% | 0.28% |
| 8 | 97.14% | 1.92% | 0.74% | 0.20% |
| 12 | 94.27% | 1.75% | 3.33% | 0.66% |
| 16 | 77.72% | 0.76% | 12.87% | 8.65% |

### Findings

Previous-CPU reuse decreased from 97.14% at eight threads to 77.72% at sixteen threads.

The default-selection fallback rate increased from 0.20% to 8.65%, approximately a 43-fold increase.

Selections of completely idle physical cores became less common at higher thread counts.

These results indicate that the availability of different wakeup-placement opportunities changes substantially as contention increases.

The statistics include background scheduling activity. Reaching the fallback does not necessarily prove that all physical CPUs were busy.

## Experiment B: Application Performance

### Objective

Measure whether topology-aware placement decisions improve application performance and whether the effects depend on workload characteristics.

### Workloads

Cache-intensive workload:

Each worker repeatedly traverses a private memory region. The working set is 4 MiB per thread.

Compute-intensive workload:

Each worker performs repeated integer arithmetic with a small memory footprint.

### Experimental Configuration

- Schedulers: Linux, scx_simple, scx_topology, scx_balanced
- Thread counts: 8 and 16
- Repetitions: 5 per configuration
- Total: 80 performance benchmark runs

Measurements were collected using Linux perf stat.

Metrics include:

- Execution time
- CPU migrations
- Context switches
- Cache references and misses
- CPU cycles
- Instructions
- Instructions per cycle (IPC)

### Runtime Results

Mean execution time in seconds:

| Workload | Linux | Simple | Topology | Balanced |
|---|---:|---:|---:|---:|
| Cache, 8 threads | 2.063 | 2.056 | 1.942 | 1.983 |
| Cache, 16 threads | 7.488 | 12.906 | 13.117 | 13.195 |
| Compute, 8 threads | 0.754 | 0.896 | 0.894 | 0.816 |
| Compute, 16 threads | 1.252 | 1.277 | 1.268 | 1.257 |

Each result is the mean of five measurements.

## Key Findings

### 1. CPU-placement behavior depends on system load

At sixteen threads, previous-CPU reuse declines considerably and default-selection fallbacks increase.

This demonstrates that CPU-placement heuristics encounter different conditions as contention increases.

### 2. Topology-aware placement can provide modest improvements

At eight threads, scx_topology achieves approximately 5.5% lower average runtime than scx_simple on the cache-intensive workload.

However, five repetitions and the observed variability do not establish a statistically reliable improvement.

### 3. Custom schedulers exhibit a substantial performance gap under heavy cache contention

At sixteen threads, all three custom schedulers are approximately 72-76% slower than Linux on the cache-intensive workload.

They also exhibit substantially more CPU migrations.

Explicit topology-aware wakeup placement does not eliminate this performance gap.

### 4. Performance degradation depends on workload characteristics

At sixteen threads, custom schedulers remain within approximately 2% of Linux's runtime on the compute-intensive workload.

This contrasts sharply with the cache-intensive workload.

The results suggest that memory-access behavior and workload characteristics are important in determining scheduling performance.

### 5. Migration counts alone do not explain execution time

Custom schedulers exhibit considerably more migrations than Linux on both workloads at sixteen threads.

Nevertheless, compute performance remains relatively close to Linux.

Therefore, migration counts alone are insufficient to explain performance differences.

### 6. Wakeup placement alone is insufficient

The custom schedulers differ primarily in wakeup placement but share the same global dispatch mechanism.

Their similar performance on the sixteen-thread cache workload suggests that modifications limited to wakeup placement may be insufficient under heavy contention.

The causal contribution of the shared dispatch queue has not been established.

## Performance Figures

### Cache Workload Runtime

![Cache workload runtime](results/figures/cache_runtime.png)

### Compute Workload Runtime

![Compute workload runtime](results/figures/compute_runtime.png)

### CPU Migrations

- [Cache workload migrations](results/figures/cache_migrations.png)
- [Compute workload migrations](results/figures/compute_migrations.png)

The figures show means and standard deviations across five repetitions.

## Repository Structure

- schedulers/baseline/: Reference scx_simple implementation
- schedulers/topology/: Topology-aware scheduler
- schedulers/balanced/: SMT-sibling-aware scheduler
- benchmarks/: Synthetic benchmark source code
- scripts/: Scheduler build and benchmark collection scripts
- analysis/: Performance analysis and plotting scripts
- results/raw/: Raw perf measurements
- results/experiment_a/: CPU-selection statistics
- results/figures/: Generated performance figures
- docs/evaluation.md: Detailed evaluation and findings
- docs/experiment-log.md: Experimental configurations and notes

## Building and Running

### Dependencies

The development environment uses:

- A Linux kernel supporting sched_ext
- Clang and LLVM
- bpftool
- libbpf
- Linux perf
- Python 3
- Matplotlib

The build scripts currently depend on a local libbpf installation and headers from the sched_ext C examples.

These dependencies must be configured before building on another machine.

### Build Schedulers

From the repository root, execute:

    ./scripts/build_baseline.sh
    ./scripts/build_topology.sh
    ./scripts/build_balanced.sh

### Run a Scheduler

For example:

    sudo env LD_LIBRARY_PATH="$HOME/.local/lib64" ./build/topology/scx_topology

The LD_LIBRARY_PATH setting is specific to the local libbpf installation used during development.

Verify the active scheduler:

    cat /sys/kernel/sched_ext/state
    cat /sys/kernel/sched_ext/root/ops

Stop the scheduler using Ctrl+C before starting another one.

### Run Benchmarks

Build the benchmark binaries from the sources in benchmarks/ before running the collection script.

Enable access to performance counters:

    sudo sysctl -w kernel.perf_event_paranoid=0

Example cache benchmark:

    ./scripts/collect_runs.sh test_cache 5 cache 8

Example compute benchmark:

    ./scripts/collect_runs.sh test_compute 5 compute 16

The arguments specify the result label, number of runs, workload, and thread count.

Results are saved in results/raw/<label>/.

### Generate Figures

Run:

    python3 analysis/final_plots.py

Figures are saved in results/figures/.

The plotting script expects the final Experiment B measurements in their original directories.

## Limitations

This project has several limitations:

- Experiments were performed on one CPU architecture.
- The machine contains a single NUMA node and one shared L3 cache.
- The balanced policy uses a machine-specific SMT sibling mapping.
- Five repetitions limit confidence in small performance differences.
- CPU frequency and thermal behavior were not fully controlled.
- Increasing worker count also increases total benchmark work.
- The cache workload's aggregate working set doubles between eight and sixteen threads.
- Experiment A measurements include background tasks.
- The root cause of the large cache-workload slowdown has not been isolated.

Consequently, these results should not be generalized to all processors or workloads.

## Future Work

Potential extensions include:

- Locality-preserving dispatch queues
- Tracking actual dispatch-time CPU placement
- Measuring cross-core versus same-core migrations
- Evaluating SMT contention directly
- Studying CPU utilization and frequency behavior
- Extending the evaluation to multi-LLC and NUMA systems

## Conclusion

This project demonstrates that topology-aware CPU wakeup placement changes scheduling behavior, but does not guarantee improved application performance.

Under high contention, wakeup-placement heuristics become less influential, while shared-queue scheduling and workload characteristics may become more important.

The results highlight the importance of considering both CPU placement and dispatch behavior when designing hardware-aware CPU schedulers.

## Attribution

The baseline scheduler is derived from the Linux sched_ext C examples. Original upstream license and copyright notices are retained in the relevant source files.

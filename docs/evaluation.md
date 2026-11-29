# Experimental Evaluation

## Objective

Investigate how wakeup CPU-placement policies affect application
performance under different levels of CPU contention.

## Experimental Setup

- Processor: AMD Ryzen 7 PRO 5850U
- CPU topology: 8 physical cores, 16 logical CPUs (SMT2)
- Cache topology: 16 MiB shared L3
- Framework: Linux sched_ext and eBPF
- Schedulers: Linux, scx_simple, scx_topology, scx_balanced
- Workloads: cache-intensive and compute-intensive
- Thread counts: 8 and 16
- Repetitions: 5 per configuration
- Total performance experiments: 80 runs
- Measurements: runtime, migrations, cache misses, IPC

All custom schedulers use the same weighted virtual-time shared
dispatch queue. They differ primarily in wakeup CPU selection.

## Experiment A: CPU-Selection Behavior

I instrumented scx_topology and ran a wakeup-heavy workload.

| Threads | Previous CPU | Idle core | Any idle | Fallback |
|---|---:|---:|---:|---:|
| 4 | 97.06% | 2.07% | 0.59% | 0.28% |
| 8 | 97.14% | 1.92% | 0.74% | 0.20% |
| 12 | 94.27% | 1.75% | 3.33% | 0.66% |
| 16 | 77.72% | 0.76% | 12.87% | 8.65% |

The fallback fraction rose approximately 43-fold from 8 to
16 threads. Previous-CPU reuse declined substantially.

Counters include background tasks, and reaching the fallback
does not prove that every CPU was busy.

## Experiment B: Application Performance

Mean runtime in seconds across five repetitions:

| Workload | Linux | Simple | Topology | Balanced |
|---|---:|---:|---:|---:|
| Cache, 8 threads | 2.063 | 2.056 | 1.942 | 1.983 |
| Cache, 16 threads | 7.488 | 12.906 | 13.117 | 13.195 |
| Compute, 8 threads | 0.754 | 0.896 | 0.894 | 0.816 |
| Compute, 16 threads | 1.252 | 1.277 | 1.268 | 1.257 |

### Finding 1: Placement depends on load

At 16 threads, previous-CPU reuse decreases and fallback
selections become more common.

### Finding 2: Wakeup placement alone is insufficient

At 16 threads, all three custom schedulers are approximately
72-76% slower than Linux on the cache-intensive workload.

### Finding 3: Performance degradation is workload-dependent

On the 16-thread compute workload, the custom schedulers are
within approximately 2% of Linux's execution time.

### Finding 4: Migrations do not independently explain runtime

At 16 threads, custom schedulers experience substantially more
migrations on both workloads, yet compute performance remains
close to Linux while cache performance degrades severely.

### Finding 5: No consistent topology-policy winner

The topology scheduler has the lowest mean cache runtime at
8 threads, but the sample size and run-to-run variability do
not establish a reliable improvement.

The additional SMT-sibling preference in scx_balanced does not
demonstrate a consistent performance advantage.

## Limitations

- Only one machine and CPU topology were evaluated.
- The processor has one NUMA node and one shared L3 domain.
- CPU frequency and thermal conditions were not fully controlled.
- Increasing thread count also increases total benchmark work.
- For cache_walk, increasing thread count also increases the
  aggregate working set.
- Experiment A counters cover background scheduling activity.
- Five repetitions are insufficient for strong claims about
  small performance differences.
- Shared dispatch queues and migrations are plausible contributors
  to the cache slowdown, but their causal roles are unproven.
- SMT-sibling mapping in scx_balanced is machine-specific.

## Conclusion

Topology-aware wakeup placement changes scheduling behavior,
but does not guarantee improved application performance.

Under heavy contention, a scheduling design must consider
dispatch behavior and workload characteristics in addition
to initial CPU selection.

Future work could investigate locality-preserving dispatch
queues and direct measurement of per-task migration costs.

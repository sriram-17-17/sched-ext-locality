Finding:
scx_topology is ~4.4% faster than scx_simple on compute,
but ~49% slower on cache_walk.

Conclusion:
always preferring a fully idle physical core is not sufficient;
placement needs to balance SMT contention against locality/load behavior.
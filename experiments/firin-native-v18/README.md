# Fırın v18 research candidate

Exact V17 parent: a75e9ae82e51ca112d5ad464fc00984b0d74a01a. No production acceptance.

Fuses the first body initialization loop with the verified V16 affine composition, when the index declaration is literally zero, initialization is an exact bounded affine function of that index, the next region composes the same array/index with a bound within the initialized prefix, and no future array read or backward CFG edge can observe the omitted state. The initialized sum is scale*bound*(bound-1)/2 + bound*bias in wrapping u64. Both initialization stores and the final reduction scan are removed; the existing process-entry array zero fill is retained. Zero-trip preserves the completed initialization index. --no-init-fold isolates the pass; --no-reduce and --no-compose disable it. All other shapes fall back. Earlier versions and workflows are preserved.

192 additional differential cases per mode include positive/fallback binary checks, zero-trip, near-u64-max counters, signed-by-subtraction bias, live array and bounds traps. Inherited V17/V16 corpus runs against V18. Independent local formula oracle: 20,000/20,000 scalar comparisons (not native acceptance). Same-host benchmark retains all V17 baselines and adds equivalent manually folded C/Rust rivals, with process startup included. No duplicate CI dispatch.

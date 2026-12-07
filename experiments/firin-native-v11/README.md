# Fırın v11 — constant-time counter summation and stronger comparators

Independent .stc compiler, Linux x86-64 native ELF. V10 exact head cef0aff4c0724d207e3986a7dd4f32dac235448d: all three workflows SUCCESS. Preserve all earlier versions and semantics.

## Tarçın

Recognize the same verified whole-loop guard, distinct u64 counter and invariant bound, exact counter increment, no interior incoming edge or extra effects as V10. New u64 accumulator form: x <- x +/- i, optionally multiply i by a literal coefficient and add/subtract a literal bias. For positive k=n-i, sum(i..n-1) = k*i+(k>>1)*((k-1)|1). The expression divides before multiplying, preserving the correct low 64 bits even for extreme counts. The scaled and biased sum updates x once and sets i=n. Zero-trip guard preserves state. Fixed number of emitted integer operations, independent of trip count. Unmatched shapes retain scalar behavior. V10 affine maps with canonical multiplier zero or one now have direct constant-time emission for all unsigned widths. No changes to language grammar, signed types, memory or ABI.

## Validation

GCC/Clang normal/no-inline/no-opt, inherited V1–V10 suite and new randomized scalar-oracle comparisons, near-u64 maximum bounds, huge runtime trip counts with arbitrary precision reference, all four widths for degenerate affine maps, functions and effect/unsupported shape fallback. Huge-count cases excluded only in no-opt where scalar execution cannot finish. Expected new cases 344 per optimized mode and 244 per unoptimized mode; report actual CI counts after validation. Historical suites remain intact. Exact V11 hosted verification pending, no local compiler-test claim.

## Performance evidence

Same-host V10/V11, GCC and Clang O3; Rust O3 on predicate, width and sum. For width and sum, compare both original source loops AND explicitly hand-composed logarithmic/closed-form C and Rust. These latter baselines are essential: a speedup over a source loop alone is not intrinsic language superiority. Same binary I/O, runtime input, exact full outputs, seven input sizes and every timed sample, seven interleaved samples, CPU affinity, process startup included. Test 20M and 200M for width and sum. Record raw samples, versions, source hashes and exact head. A 5x target applies against strong equivalent rivals where achievable; report misses as well as wins. No production acceptance or global parity claim.

Deferred: signed arithmetic, arrays/ownership, broader algebraic transforms, public ABI and Windows. Retire completed V10 one-shot workflow, preserve its history/artifact.

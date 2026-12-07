# Fırın v10 — logarithmic affine loop composition

Independent research .stc compiler, Linux x86-64 ELF. No Rust source generation, external compiler invocation during .stc compilation, or mandatory application runtime. Prior versions and legacy Evo preserved.

## Tarçın optimization contract

For a verified complete while loop, require a distinct u64 counter i and invariant u64 bound n, condition i<n, exactly one state update x <- a*x+b (also multiplication only, addition only, subtraction, or multiply-subtract), followed by i=i+1 and the back edge. Constants may be u64 literals or explicitly cast unsigned literals; x may be u8/u16/u32/u64. Reject every other IR shape, state/counter/bound alias, and all edges into the interior. No I/O, traps, calls, extra state changes or hidden costs in the matched body.

Preserve zero-trip behavior and final counter/bound. For a positive trip count k=n-i, compute the affine power by repeated squaring at runtime. A pair (a,b) represents f(x)=a*x+b; f composed with itself is (a*a,a*b+b). All operations are in the unsigned ring modulo 2^w; computing the low w bits using u64 arithmetic is exact because truncation is a ring homomorphism. Each set bit applies the current power to x, then square the pair and shift k right. At most 64 iterations for all valid u64 inputs. Preserve caller locals and pools using scratch registers only. --no-opt retains the original scalar path. This is a bounded codegen rewrite, not a general loop optimizer, not a formal proof of the entire compiler.

## Evidence and performance ambition

User direction: seek at least 5x speedup over relevant optimized rival implementations (e.g. rival 5ms, Fırın 1ms) where semantics-preserving algorithmic transformations allow it. Treat as a measured research target, not a guarantee for every program. Compare against strong optimized baselines and report unsuccessful cases. No benchmark-specific constant or output, weakening safety, or skipping observable work. Include startup and exact binary I/O; runtime data supplied through stdin.

V9 exact head 20d22c9118d7fab64a9f5a6231f50ad2d82fa1e6: general, native and benchmark CI SUCCESS. V10 tests inherit 3,367 cases per mode and add randomized widths/forms, nonzero counter starts, near-u64 limits, large runtime iteration counts, nested functions/loops, negative fallback shapes and effect preservation. Huge-count cases run only in optimized modes, using independent matrix reference; scalar modes use bounded counts. New suite runs first in hosted conformance; historical suites retained. No local compiler test claim until evidence exists.

Benchmark same-host V9/V10 (identical STC), GCC/Clang O3 and Rust O3 where applicable; 20M iterations for all four workloads and 200M width scaling, seven shuffled pinned-CPU samples, full binary I/O checked on all measured runs. Reports include exact head, source hashes, compiler versions, raw samples. Width noinline C option does not change its loop; interpret as ordinary duplicate control, not a call benchmark. V9 completed one-shot workflow retired, artifacts/history preserved.

Deferred: signed types, checked casts, broader loop/CFG transformations, arrays, ownership, platform ABI/Windows and self-hosting. No production or universal parity acceptance.

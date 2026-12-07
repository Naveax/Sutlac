# Fırın v12 — bounded fixed-size arrays and checked indexing

Independent native .stc research compiler, Linux x86-64. All older versions and legacy Evo preserved. V11 new compiler's six conformance steps and hosted benchmark/general CI succeeded; full historical conformance was still running at V12 preflight.

## Array contract

After function definitions and before scalar declarations, declare `array a[4096]`. One to four arrays; literal lengths 1..4096, total at most 16384 u64 elements (131072 bytes). Arrays are zero initialized in the main stack frame, above existing private ABI slots. No pointer, alias, heap, array argument, array return, function access or dynamic allocation. Elements and indices require u64. `a[index]` reads; `set a[index] = value` evaluates index then value exactly once, checks bounds, then writes. Out-of-range access terminates with status 76 before accessing memory. Expressions retain existing I/O and modulo error semantics (74/75). No claim of general memory safety or stack availability under arbitrary external resource limits.

Typed IR ALOAD/ASTORE checked before and after symbolic inlining. Direct SIB-addressed loads/stores, constant-index folding, canonical register widths. Tarçın conservatively removes redundant checks inside a verified loop with guard i < literal bound when the bound does not exceed the corresponding array length, no branch enters the loop interior, and the index is an exact unmodified copy of i. Track stack provenance, kill proof at first scalar write to i; derived indices, calls returning indices, and insufficient bounds retain checks. --no-opt retains checks. No vectorization yet.

## Validation

Inherited V1–V11 tests plus new array zero-initialization, max sizes, all local register indices, expression spills, function calls preserving index, random writes, alias isolation, invalid declarations/types, out-of-range and effect order, range proof invalidation and data workload checks. Hosted GCC/Clang three modes; latest suite first, historical suites retained, timeout raised to 15 min to accommodate growth. No local compiler test claim.

## Benchmark

Same-host V11/V12 and C/Rust controls for prior scalar workloads. New array workload is 4096 u64 elements initialized from runtime input, each round updates all elements and sums all results. 2000/20000 rounds (8.192M/81.92M updates), exact 8-byte I/O, same semantics on C/Rust; V11 does not support arrays, excluded for this workload. C and Rust may vectorize; report actual misses against strong baselines. Seven shuffled pinned-CPU samples and full output checks. No claim of 5x until measured. Prior benchmark artifacts retained, completed V11 one-shot workflow retired. Deferred SIMD, signed types, dynamic allocation, ownership and Windows.

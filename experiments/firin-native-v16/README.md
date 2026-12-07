# Fırın v16 — nested affine array composition

Independent native Linux x86-64 compiler experiment; V15 and all prior versions preserved. No changes to source-language grammar or wrapping unsigned semantics.

## Tarçın transformation

Match a complete rectangular two-level loop: distinct u64 round and limit locals, round < limit, reset inner index to zero, inner index < positive literal bound <= declared array length, same-array update a[i] = a[i]*constant +/- literal or invariant local (including the current round), wrapping total += a[i], exact unit increments and back edges. Multiplication and bias are optional. No other instructions or incoming branches into the interior from outside the region. Reject aliases between counter/limit/index/accumulator, index-dependent bias, accumulator-dependent bias, other arrays, I/O, calls, trapping operations and unsupported shapes. All IR verified first. No benchmark names or fixed output values.

For each element, a step maps x'=A*x+B*r+C, s'=s+D*x+E*r+F, r'=r+L, where initial D=A,E=B,F=C,L=1. Squaring yields (A²,AB+B,AC+BL+C,D+DA,2E+DB,2F+DC+EL,2L). Compose selected powers into x=alpha*x0+beta and accumulated contribution s=gamma*x0+delta. Use at most 64 binary-exponentiation iterations, then one pass materializes each changed array element and adds its contribution to the existing total. All operations modulo 2^64. Complexity O(log rounds + elements), not O(rounds*elements). Zero rounds preserve all state; completed rounds preserve outer/inner counters and untouched suffix/other arrays. Workspace 19 qwords after the existing feature slot, disjoint from source array storage and private ABI. --no-compose disables only this pass, flags may be combined to compare SIMD/scalar controls. No hidden runtime library. No formal compiler-wide equivalence proof.

## Validation

Local mathematical model compared against independent 4x4 homogeneous matrix reference for 12,000 random cases, with 6,000 direct scalar checks. These are not compiler acceptance. New 173 native differential cases per mode check entire arrays, other arrays, final counters, nonzero starts, high-bit and maximum bounds, arbitrary multipliers, repeated application, effects and fallback, all nine local-register encodings. Very large counts use the matrix oracle only in optimized modes. Inherited V14 test copy changes only the vector-byte assertion on one nested loop, whose native output is still checked; old V14 original unchanged. Exact hosted GCC/Clang conformance required, historical suites retained, timeout increased to 25 minutes. V15 benchmark/general CI passed; historical native run in progress at preflight.

## Benchmark

Same-host V15/V16 auto and --no-compose, SIMD width controls and no-opt; GCC/Clang O3/native, manual 4x4 matrix composition C/Rust (including native ISA). Original array workload and new array_state workload observing final array through a dependent hash, 4096 elements at 2000/20000 rounds. Exact binary I/O, 7 shuffled pinned process timings and full output equality. Retain five prior scalar workloads. All raw samples, exact head, source hashes and disassembly archived. Compare automatically optimized source loops and hand-composed algorithms separately; 5x over strongest comparable rival remains a research goal. No claim of universal superiority. No production merge.

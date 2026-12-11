# Fırın v13 — bounded SSE2 map/reduce

Independent .stc -> verified IR -> direct Linux x86-64 ELF. V12 source and all prior revisions retained. V12 six native conformance steps and benchmark passed; general/historical CI tracked separately. No production acceptance.

## Transform

Tarçın matches the complete verified main-body loop `while i < literal` with an optional same-array map `a[i] = a[i] * literal +/- invariant` and mandatory wrapping u64 reduction `total = total + a[i]`, followed by exactly `i = i + 1`. The multiplier can be omitted or have at most two set bits, including zero. Bias is an optional literal or scalar local distinct from counter and accumulator. The loop must access exactly the same index and array, bound <= declared length and <=4096, bound >=8, no interior branch targets or other instructions. All operands checked by the existing type verifier. No calls, traps, input/output, derived indices or observable intermediate state in the matching loop. Other shapes retain V12 scalar code.

Uses mandatory x86-64 SSE2 (no runtime ISA detection necessary), unaligned vector loads/stores, shift/add multiplication, four independent two-lane reduction registers, unsigned chunk guard, horizontal reduction and exact scalar tail of at most seven elements. Zero-trip preserves accumulator/index/array. All operations wrap modulo 2^64, so regrouping the sum is exact. No array reference or alias escapes. --no-vector disables only this pass; --no-opt disables all. No AVX2/AVX-512 emission, dispatch, dynamic allocation or general loop-vectorization proof yet.

## Test

Inherited suites plus randomized whole-array and accumulator comparisons vs Python and --no-vector, all nine local-register encodings, arbitrary initial indices including u64 max, odd lengths/tails, wrapping constants, rejected shapes and effect/bounds fallback. Optimized tests also check actual SSE2 instruction bytes and absence under --no-vector. Hosted GCC/Clang three modes. No local exact compiler test claim.

## Benchmark

Seven interleaved pinned-CPU samples, same executable workloads and exact binary output checks. V12/V13 identical STC, including array 4096 x 2000/20000 updates, V13 --no-vector and --no-opt. C GCC/Clang O3 and -march=native, Rust O3 and target-cpu=native for array. Preserve hand-optimized affine/sum controls in earlier cases. Include process startup, source hashes, exact head and emitted disassembly. Retire completed V12 one-shot benchmark workflow, preserve old artifact. Report actual comparison, including misses against native-ISA baselines. 5x target is research, not a guarantee.

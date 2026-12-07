# Fırın v14 — AVX2 runtime dispatch

Independent native Linux x86-64 research compiler. Builds on V13's checked map/reduce recognition, unchanged grammar and IR. Preserve earlier sources and historical evidence. No production acceptance.

## ISA selection

For optimized array programs, reserve one 64-bit feature slot after all arrays (outside scalar/call/spill slots). Before source initialization, CPUID leaf 0 checks max basic leaf >=7; leaf 1 requires XSAVE, OSXSAVE and AVX; XGETBV(0) requires XMM/YMM state enabled (bits 1 and 2); leaf 7 subleaf 0 requires AVX2. Only then set feature word to one. Probe before local initialization because CPUID clobbers RBX. Otherwise leave it zero. No AVX instruction executes unless feature and trip guards pass. AVX2 works on 16 elements per chunk with four independent 256-bit accumulators and unaligned vector memory operations; same sparse multiplication and invariant bias restrictions as V13. Horizontal reduction, VZEROUPPER, then inherited SSE2/scalar tail. Exact wrapping u64 behavior and bounds. --sse2 removes detection and AVX2 emission; --no-vector disables both SIMD paths; --no-opt disables all optimization. No AVX-512 yet.

## Validation

Inherited V1–V13 suites, plus randomized whole-array comparison against Python and SSE2/scalar, all nine index registers, boundary lengths and starts, feature slot isolation across calls, runtime false-feature branch simulation by zeroing only the feature-setting immediate in a test executable. Simulation is not a physical unsupported-CPU test. Local representative instruction encoding disassembly compared to GNU assembler (equivalent instructions, not necessarily identical bytes, since assembler selects two-byte VEX when possible). Exact hosted tests pending at authoring. No local full compiler acceptance claim.

## Benchmark

Same-host V13/V14 auto/SSE2/no-vector/no-opt, C GCC/Clang O3 and native ISA, Rust O3 and native CPU. Same .stc and binary I/O, 7 pinned interleaved samples, 2000/20000 rounds, exact checksum, raw results and disassembly. Prior scalar benchmarks retained. Process startup included. User target 5x over strong equivalents remains a research objective, not a guarantee. Retire completed V13 benchmark workflow only; keep history/artifact. No merge.

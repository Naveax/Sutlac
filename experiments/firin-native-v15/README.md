# Fırın v15 — guarded AVX512F map/reduction

Independent native Linux x86-64 research compiler. Preserve earlier versions and V14's verified map/reduction recognition. No new grammar or IR semantics.

## ISA and bounds

After the existing AVX2 CPUID/XGETBV checks, additionally require CPUID.7.0:EBX.AVX512F (bit 16), and XCR0 bits 1,2,5,6,7 (mask 0xe6). Store a separate feature byte inside the existing private eight-byte feature slot. Both bytes must be enabled before entering the AVX512F path. No EVEX instruction executes without these guards. Conservative requirement includes AVX2 because reduction uses inherited YMM instructions. Four independent ZMM accumulators, 32 u64 elements per block, unaligned vmovdqu64, shift/add sparse constant multiplication, wrapping reduction. Extract upper halves, vzeroupper, then AVX2/SSE2/scalar residual loops. Guards preserve zero-trip and bounds. --avx2 disables AVX512 only, --sse2 disables AVX2/512, --no-vector disables vectorization, --no-opt disables all optimizations. No physical unsupported CPU certification, no AVX512DQ/BW/VL dependency intended. No general SIMD or memory safety proof.

## Validation

Inherited tests plus 171 new complete-output differential cases per mode, including all nine register encodings, odd lengths, arbitrary starts including u64 maximum, independent Python unsigned oracle, --avx2/--sse2/--no-vector controls, and false AVX512 feature simulation. Existing false AVX2 feature simulation clears the first byte, disabling both wide paths. Representative EVEX encoding compared with GNU assembler; exact compiler verification in hosted CI. Historical runs retained; timeout raised to 20 minutes. V14 new six steps and benchmark/general CI passed at preflight; historical CI still active. No local full compiler acceptance claim.

## Benchmarks

Same-host exact STC, prior scalar cases and 4096-element array at 2000/20000 rounds. V14/V15 automatic, AVX2, SSE2, no-vector, no-opt and C GCC/Clang O3/native, Rust O3/native. Seven pinned interleaved samples, process startup included, full binary-output verification, raw measurements and generated disassembly. Host ISA flags recorded; AVX512 performance attribution requires supporting host. Retire completed V14 one-shot benchmark workflow, keep artifacts. The 5x goal is a research objective against strong equivalent baselines, not universal superiority. No production merge.

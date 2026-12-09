# OCAK: unified exact CPU/GPU research lane

2026-12-09 scope update: GPU and MANTI-like numerical research are again
part of SUTLAC. MANTI main 522bb434146078b46ee9204aef446e18d68475ee is a
read-only research reference, not imported code. Preserve separate repository,
history, benchmarks and licenses; no claim of inherited acceptance.

| Phase | Deliverable |
|---|---|
| G01 | Exact portable integer/GF(2) SUTLAC kernels, independent CPU oracle |
| G02 | Typed compute IR, shape/stride/range and ownership contracts |
| G03 | Exact wide integer and rational arithmetic, checked promotion/fallback |
| G04 | DAG fusion, sparse/incremental execution, CPU SIMD and calibrated CPU routing |
| G05 | Explicit device buffers, transfers, events, error custody and CPU fallback |
| G06 | GPU code generation from shared typed compute IR; initial NVIDIA target, no CUDA source required in user kernels |
| G07 | Persistent kernel/cache, CPU/GPU partition, deterministic reductions |
| G08 | Certified geometry and physics, exact fallback on uncertain results |
| G09 | Device-specific correctness, physical GPU benchmarks, independent holdout |

G01 seed: gf2_clmul_lo.stc computes carryless multiplication modulo x^64,
two little-endian u64 inputs, one little-endian u64 output. No integer
carry, no floating approximation, no implicit host/device transfer.
Python polynomial oracle and shift recurrence agree on 612 vectors.
This is reference-model validation, not actual FIRIN/GPU execution.
With a built FIRIN run: python3 test_gf2.py --firin /path/to/firin.
Physical GPU and nvcc unavailable in local environment. GPU UNVERIFIED.
No GPU performance claim or MANTI port claim. CPU self-hosting stays P0;
OCAK proceeds alongside it, and backend selection must preserve semantics.

# DEFERRED: external compute work

Latest user direction: finish SUTLAC itself and prove the promised performance before revisiting OCAK, MANTI, GPU or external compute integration. No active implementation, compilation, dispatch or benchmarking in this lane. Existing notes below are archival only.

# OCAK / external compute provider boundary (draft, not an ABI)

Authoritative scope correction 2026-12-09: MANTI performs the numerical work.
SUTLAC prepares a replaceable integration boundary only. Do not compile,
port, duplicate, dispatch or benchmark MANTI/GPU code in this lane.
No new GPU compiler/backend is authorized. Existing G01 seed and historical
tests remain archived research, not an approved compute engine.

Read-only source anchor: Naveax/MANTI main
522bb434146078b46ee9204aef446e18d68475ee, include/manti/manti.hpp blob
2e6631c5042df6cfe3daa20cb4dc15fdb18316f4. It exposes C++ contact/rational
types through a legacy facade. It is not a stable external ABI or a
universal operation endpoint. No claim of actual provider integration.

Proposed internal seam (names provisional, deliberately not callable yet):

- An immutable request describes operation, versioned semantics, input and
  output shape, integer width/signedness or exact rational encoding.
- Provider discovery advertises supported operation/semantic versions,
  execution mode, limits and actual device capability. Unknown is not
  equivalent to unsupported or available.
- Numeric values and buffer ownership remain explicit. No implicit
  narrowing, float conversion, pointer sharing, or host/device transfer.
- Provider results carry success or a typed failure, exact output contract,
  provider identity/version and request correlation. Never invent output,
  claim hardware use, or silently select approximate arithmetic.
- Cancellation, cleanup and retry semantics are defined before connecting
  real execution; no partial result is treated as complete.
- MANTI is the initial planned provider. A future replacement must satisfy
  the same independent conformance cases before selection changes.
- ABI, FFI/IPC choice, device allocation, provider loading and real dispatch
  remain NOT IMPLEMENTED. Choose those only after inspecting actual MANTI
  APIs and receiving authorization to integrate; do not prescribe a fake ABI.

FIRIN/self-hosting development is independent of this interface. No GPU
lowering or code generation work is in the current queue.

## Archived previous expansion plan (superseded)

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

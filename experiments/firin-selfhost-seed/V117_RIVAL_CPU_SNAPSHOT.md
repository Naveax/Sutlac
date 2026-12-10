# Frozen V117 rival/CPU snapshot (2026-12-08, audited 2026-12-10)

Measured head: cae583b7216b4210c0716eecb9272040c42815c2
Original run: https://github.com/Naveax/Sutlac/actions/runs/48089319859
Historical raw aggregate: https://github.com/Naveax/Sutlac/actions/runs/48159356790/job/147807362405
Aggregate artifact: https://github.com/Naveax/Sutlac/actions/runs/48159356790/artifacts/16214292557

No benchmark rerun; per-rival ratios recomputed from FINAL_CASE and
V117_GF2_CASE logged goals. All 12 classical and 2 GF2 jobs retrieved.
Global best-rival medians and strict counts agree with the historical
14-artifact aggregate. This snapshot is not a new acceptance or a
measurement of the self-host branch or newer V128 candidates.

## Per-rival median rival_ns / Firin_ns

Values above 1 mean Firin is faster. The median is computed over per-case
ratios, not a ratio of aggregate times. No rounding in gate decisions.

| Rival | Classical body (774) | Classical process (774) | Classical native process (774) | Classical compile (258) | GF2 body (30) | GF2 native process (30) | GF2 compile (30) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Firin (normalized) | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| gcc | 1.095 | 1.219 | 3.076 | 21.118 | 4.651 | 3.184 | 26.638 |
| clang | 1.109 | 1.219 | 3.085 | 30.958 | 4.859 | 3.188 | 37.622 |
| g++ | 1.097 | 1.218 | 3.088 | 28.924 | 4.789 | 3.199 | 33.664 |
| clang++ | 1.128 | 1.619 | 6.966 | 44.371 | 4.476 | 7.302 | 50.042 |
| rustc | 1.073 | 1.366 | 4.504 | 71.208 | 1.184 | 4.759 | 48.272 |

Compiler versions from original classical job 147558297056: GCC/G++ 13.3.0,
Clang/Clang++ 18.1.3, Rustc 1.98.0.

## CPU vendor split (classical only)

| Rival | AMD body (519) | Intel body (255) | AMD native process (519) | Intel native process (255) | AMD compile (173) | Intel compile (85) |
|---|---:|---:|---:|---:|---:|---:|
| gcc | 1.087 | 1.155 | 2.985 | 4.032 | 21.613 | 20.127 |
| clang | 1.102 | 1.125 | 2.991 | 4.051 | 32.716 | 28.957 |
| g++ | 1.086 | 1.153 | 2.987 | 4.067 | 30.196 | 27.524 |
| clang++ | 1.125 | 1.192 | 6.521 | 9.673 | 45.754 | 42.340 |
| rustc | 1.051 | 1.158 | 4.331 | 5.942 | 71.653 | 70.558 |

AMD: EPYC 7763, 9V45, 9V74; Intel: Xeon 6975P-C.
Shards are not identical cross-vendor workload subsets; do not interpret
this observational split as a controlled CPU comparison. GF2 CPU model
is not printed in the case logs and is not assigned by assumption.

## Gate

Classical body 4/774; process 0/774; native process 0/774;
compile 258/258. GF2 body/process/native process 0/30 each,
compile 30/30. Total 292/2700; 2408 unmet. NO-GO.
Worst classical body ratio 0.131094; median 1.051635.
All ratios scoped to the frozen bounded workloads and benchmark method,
not universal language performance. New bootstrap improvements receive
no independent frozen credit without an exact independent benchmark.

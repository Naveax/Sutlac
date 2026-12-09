# Fırın v33 measured profile selection

Exact V32 parent 9df6c1f3d53542b54cecf1c517e84fd7d3105d1c. This is external profile-guided pass selection, not compiler-internal edge-count or branch-probability PGO. Reuses unchanged V32 native compiler and its strict single-output body timing ABI. Eleven safe presets, identical generated binary deduplication, exact source/compiler/host/boot/affinity binding. Training and holdout input sets must be disjoint. Select only using training, minimum 5% and 50ns median improvement plus per-input regression guard. Held-out data may reject the selected profile but never tune it. Default fallback, ordinary non-instrumented output from apply. No arbitrary profile flags; stale identity rejected. Profiles are local research data, not signed release attestations.

Seven workloads, three training and three held-out inputs each, 21/31 measured samples plus three warmups, pinned core, randomized order, raw ns (timer overhead included), no-opt checksum validation. Hosted GCC/Clang matrix, profile application independently checked on five inputs per workload, stale identity and unknown mode rejection, overlapping corpus rejection. Performance and acceptance pending.

Usage:

```sh
python3 profile_select.py train --compiler ./firin --source ./program.stc --corpus ./inputs.json --out ./profile.json
python3 profile_select.py apply --compiler ./firin --source ./program.stc --profile ./profile.json --out ./program
```

Corpus example: {"train":[[257],[4096],[12000]],"holdout":[[17],[7001],[20000]]}. Each array contains all unsigned u64 input words. All outputs must be one u64; failing/trapping workloads are rejected. Output paths must not exist. Retrain when compiler, source, boot or host changes. Profiles do not claim universal improvement or production readiness.

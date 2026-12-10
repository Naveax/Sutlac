# Performance acceptance: fastest independent rival (2026-12-10)

For every measured workload, CPU/host, metric and exact candidate,
the reference is min(GCC, Clang, G++, Clang++, rustc) median time
on the identical admitted workload. Require equivalent observable output,
same inputs and timing scope, optimized independent reference builds,
randomized measurement order and raw samples. Never choose a slower
rival to claim a win.

* ratio = fastest independent rival median / candidate median.
* ratio <= 1: NO WIN, zero performance acceptance credit.
* ratio > 1: independent lead only; still not the final 5x target.
* 5 * candidate <= fastest rival: 5x candidate criterion passes.
* Missing competitor, invalid output, different scope, or missing
  raw evidence: NOT MEASURED, no acceptance credit.
* Internal parent-to-candidate changes are diagnostic only. Native
  correctness CI success is not a performance win.
* Keep P95/P99 regressions and guard failures visible; no automatic
  default promotion. Do not aggregate incompatible hosts or metrics.
* New diagnostic suites never alter the frozen V117 292/2700 ledger.
  Only an exact independent frozen-workload measurement and audit can.

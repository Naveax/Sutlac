# STC-first historical experiment replay

Scope: historical first-party algorithm experiments, including rejected candidates. Keep independent Python oracle, C/C++/Rust competitors, ABI/ISA probes and historical benchmark inputs unchanged. A portable STC algorithm replay is not evidence that an optional native ISA path has been ported. Record exact source, native executable, oracle corpus and performance separately. Do not mark historical experiments replayed merely because a later algorithm is equivalent.

| Order | Historical slice | Algorithm family | Replay state |
|---|---|---|---|
| 1 | S209 | Sequential/fused polynomial, 3/4-bit windows, unroll, PCLMUL Barrett | Four pure STC sources and multiply source HOSTED PASS (S213 run49314814945); original 3321 rows and 8192 products replayed on both compilers. S214 hardware backend local oracle/ABI PASS; full STC hardware replay pending |
| 2 | S208 | Compact coefficient windows, sparse skip | STC generator and explicit op52 candidate prepared; native CI pending; other window layouts OPEN |
| 3 | S207 | GFNI matrix | OPEN |
| 4 | S206/S205 | Scalar matrix and cold ELF layout | OPEN |
| 5 | S204/S203/S202/S200 | Table maps, compact geometry, SWAR, sparse dispatch | OPEN |
| 6 | S201 | Near-power XOR | OPEN |
| 7 | S199 | Register polynomial windows and unroll | OPEN |
| 8 | S198/S197/S196/S195/S194 | Quick leaf, carry split, two-term XOR | Existing experimental STC emitter for S196; independent source-level replay OPEN |
| 9 | S193/S191/S190 | Native GF2 windows/masks/fusion | Existing STC sources; audit original exact tests before giving replay credit |
| 10 | S192 | Sparse SSE2 threshold variants | OPEN |
| 11 | S189/S188/S187 | Batch geometry, map compression | OPEN |
| 12 | S185/S184/S183 | Hybrid GF2 polynomial/matrix | OPEN |
| 13 | S181/S180/S179/S178 | Period, batch, floor-sum and SSE2 | OPEN |
| 14 | S176/S175/S174/S173/S172/S170 | Vector reduction, prefix, cache, ISA policy | OPEN; native hardware/ABI checks remain independent |
| 15 | Earlier V/S experiments | Full repository inventory | OPEN; enumerate exact sources before coverage claim |

Acceptance: each original algorithm gets a pure STC implementation where expressible; hardware-specific semantics additionally require STC lowering and independently verified execution on capable hardware plus safe fallback. Native executable must be self-host compiled, and original input/oracle coverage and frozen rival score must remain distinguishable. Never weaken gates or silently drop unsuccessful variants.

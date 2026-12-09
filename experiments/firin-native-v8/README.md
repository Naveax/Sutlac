# Fırın v8 — typed boolean function signatures (research)

Independent .stc -> typed stack IR -> Linux x86-64 ELF64. Builds on v7. No Rust source generation or external compiler/linker during source compilation. C17 bootstrap implementation. Experimental only.

## Contract

- Parameters and return annotations support u64 and bool; omitted annotations still mean u64. Arguments, stores and returns must match the declared type exactly. Boolean representation is canonical 0 or 1; private ABI carries both types in existing 64-bit slots.
- Equality and inequality accept operands of the same type, including bool. Arithmetic, modulo and ordering require u64. No implicit conversion or boolean arithmetic. write64 and exit remain u64.
- The existing symbolic inline pass may build templates of total comparisons and boolean constants. Only literal/local argument sequences are substituted. Calls with effects/traps or unsupported control flow retain the general ABI; verify before and after transformation. Existing fast arithmetic and return-diamond machine-code paths explicitly require u64 signatures.
- Earlier-only calls, nine local/parameter slots, four parameters, sixteen functions, no recursion or function I/O, bounded IR/stack budgets remain.

## Verification

V7 passed exact native and general CI at ef5ed0eacdd16e440274ff471bebe3878a63c581 (runs 47699687950 and 47699687904). V8 preserves all original versions; three historical V7 negative cases were updated in the V8 copy because their prior constructs are now legal. New conformance tests exercise typed calls, bool equality, type mismatches, nested calls, caller preservation, argument order, modulo trap, skipped paths, forward compatibility and deep expression spills. Six GCC/Clang modes run via native CI. No local verification claim; hosted results must be checked against exact head.

Run `python3 test_v8.py`, with `CC=clang` and/or `FIRIN_NO_INLINE=1` / `FIRIN_NO_OPT=1` as appropriate.

## Benchmark

`FIRIN_CASE=nested|early|predicate python3 bench_v8.py` (choose one case). Same-host V7/V8 and GCC/Clang O3 controls; predicate includes Rust O3. Nested and early use identical STC. Predicate uses a typed bool function in V8, equivalent direct comparison in V7, and equivalent C/Rust loops. Exact 8-byte input/output equality on seven sizes and every timed sample; 20M iterations, seven randomized interleaved process wall-time samples, pinned CPU, two warmups, separate compile timing. Raw reports uploaded by the experimental hosted benchmark. No parity/safety certification from these limited workloads. No production merge.

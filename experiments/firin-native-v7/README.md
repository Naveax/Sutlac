# Fırın v7 — typed boolean locals and register-only conditional returns (research)

Independent .stc -> verified typed stack IR -> direct Linux x86-64 ELF64. C17 bootstrap host; no external source compiler or linker invoked during native .stc compilation. Earlier v1–v6 and legacy Evo preserved. Experimental, not production-ready.

## Types and syntax

Optional explicit `let x: u64 = expression` and `let active: bool = true` declarations. Unannotated locals retain u64, not inferred bool. Boolean constants true/false and u64 comparison results are stored in typed bool locals and can be used directly in if/while conditions. Local assignment preserves declared type. Arithmetic and comparisons still require u64 operands (bool equality not supported); call arguments, returns, write64 and exit remain u64. Parameters may have optional : u64 and signatures optional -> u64; bool parameters/returns are rejected for now. No implicit casts. bool/u64/true/false are now reserved words, a deliberate source compatibility restriction. Per-function local types are retained and checked before and after inlining. Runtime bool representation is canonical 0 or 1 in existing 64-bit local slots. No new ownership, arrays, floating point, recursion or public ABI.

## Tarçın conditional-return optimization

Recognize the whole verified two-parameter declaration-free return diamond: one unsigned comparison, two total pure binary arithmetic return expressions, exact internal branch edges, no side effects or traps. Operands must be original parameters or literals. At expression stack base zero, args already reside in rax/rcx. Emit the two candidates in scratch registers and CMOV the chosen result without building a stack frame; use TEST/sign-bit condition for unsigned x < 2^63. With --no-inline, use a frame-free register ABI entry and real CALL/RET. More complex patterns or nonzero stack base retain the general path. --no-opt disables the optimized call path. All arguments are evaluated once in original order even if unused. Fast entry never reads callee pool registers. Local/pool register preservation unchanged. This is bounded pattern-based codegen, not general control-flow inlining.

## Reproduce

```sh
python3 test_v7.py
FIRIN_NO_INLINE=1 python3 test_v7.py
FIRIN_NO_OPT=1 python3 test_v7.py
CC=clang python3 test_v7.py
CC=clang FIRIN_NO_INLINE=1 python3 test_v7.py
CC=clang FIRIN_NO_OPT=1 python3 test_v7.py
python3 bench_v7.py
FIRIN_CASE=early python3 bench_v7.py
```

The benchmark needs the sibling v6 directory. Local 2026-12-06: six GCC/Clang modes each passed 2,560 cases (15,360 executions), including 304 new V7 cases. Additional GCC UBSan optimized run passed 2,560 cases. No-inline inherited v1/v2 suites run default, later function suites disable inline. Negative type/ABI checks, typed bool loops, unsigned boundary comparisons, 240 randomized return-diamond combinations, argument effect/trap preservation, deep spill fallback and all nine local register preservation tested. No general safety proof.

## Exact local benchmarks

AMD EPYC 9V74 Linux x86-64, GCC 14.2 and Clang 17, pinned CPU, 20M iterations, seven shuffled interleaved samples, five build samples, two warmups. Both v6 and v7 compile identical .stc workloads, verify full 8-byte output on seven input sizes and each timed sample. Timing includes process startup. Disassembly of optimized early workload confirms no CALL, TEST and CMOV; no-inline has a real CALL to the frame-free entry.

| Variant | Nested runtime ms | Early runtime ms |
| --- | ---: | ---: |
| Fırın v6 | 29.014 | 50.178 |
| Fırın v7 default | 28.877 | 27.381 |
| Fırın v7 no-inline | 64.912 | 34.400 |
| Fırın v7 no-opt | 104.592 | 142.816 |
| GCC C inline | 29.553 | 28.622 |
| GCC C noinline | 57.729 | 30.159 |
| Clang C inline | 30.405 | 27.214 |
| Clang C noinline | 52.658 | 29.962 |

V7 early runtime median 45.43% lower than V6, roughly 1.83x speedup. Nested medians effectively unchanged. V7 early build median 1.970 ms and 546 bytes; nested 2.056 ms and 688 bytes. Build timings include startup, not compiler build. Raw sample ranges overlap for optimized C/V7. Shared host, only two workloads, no strict parity or general superiority claim. C runtime/hardening features differ.

Exact compiler blob 819b22e2d5b9d7f6485baf0881295c7bc2e9946c, SHA256 2a32430f46be563b5483e43ad0de5acb977c5ead457cb8156ede90591b9b9b3b.
Raw JSON verified against local files:
- nested: b260268e740a21dd3cf4d2b92012a7d21b062757, SHA256 b35b53767498ab650590272a563275117fa40cf0ba793e71948217a1d63b702d, checksum 019282789330fc7f.
- early: 38b07d7a9b37a3c1bba079a531ecfbe0702844cf, SHA256 aeac770e0737a75eeaa72768b9f36171df3c5ae8f04b98e1aa456709d3549a2e, checksum 701c60cd3852aebc.

Next: general typed function signatures including bool, explicit fixed-width integer semantics and broader memory/data structure design, followed by measured conformance. No production merge.

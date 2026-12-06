# Fırın v4 — bounded multi-statement functions (research)

Independent .stc -> typed stack IR -> direct x86-64 ELF. Preserves v1–v3 and legacy evo. C17 bootstrap host, no Rust source generation or external compiler/linker during source compilation. Linux x86-64 only; no production acceptance.

## Language and ABI

Functions may contain a declaration prefix (let), assignments (set), while and if/else blocks, and one final u64 return. At most 16 functions, four parameters, nine total parameters/locals per function. Calls may target only earlier definitions, including calls in initializers and expressions. This ensures an acyclic bounded call graph. No recursion, forward declarations, early returns, nested declarations, function I/O or captures. Inherited wrapping u64 and modulo semantics remain; argument evaluation left to right, modulo zero exits 75 if evaluated.

A single typed IR verifier covers main and function bodies. Parameters are initialized at entry; each other local is initialized once in the declaration prefix. Reject loads before initialization, type/arity mismatches, branch targets into the prefix or nonempty expression stack, incorrect terminals, and unsupported I/O. This is structural verification for the bounded parser-generated IR, not general SSA/dominance verification or an ownership proof.

Private ABI: caller frame 560 bytes; outgoing arguments at offsets 528..559; callee frame 640 bytes, saves used local registers at 560..631, loads arguments from caller frame, restores saved registers and returns rax. Each call has its own frame and existing expression spill/save slots. Fast binary-leaf register ABI and limited inline path remain. The old leaf-only ABI comment describes the v3 predecessor; v4 general frame supports callee-to-callee calls. Literal pooling and recurrence-bound analysis run in main only; function bodies retain other verified peepholes. No public platform ABI or recursion support.

## Reproduce

```sh
python3 test_v4.py
FIRIN_NO_INLINE=1 python3 test_v4.py
FIRIN_NO_OPT=1 python3 test_v4.py
CC=clang python3 test_v4.py
CC=clang FIRIN_NO_INLINE=1 python3 test_v4.py
CC=clang FIRIN_NO_OPT=1 python3 test_v4.py
python3 bench_v4.py
```

2026-12-06 local exact compiler blob db3e1f6f292a41d70300bb7b34ff03a1d97222a9, SHA256 daf2fed0a9c45f26f212b76934dc7b9fab71cd5487a9ac629b1b7a10312f3876. Six GCC/Clang mode runs passed 639+783+276+207 = 1905 logical case executions each, 11430 total. The inherited v3 forward-call negative was updated to reject an actually forward call rather than a now-supported earlier-definition call; original v3 suite remains unmodified on its original compiler. In no-inline runs inherited v1/v2 cases use default mode and v3/v4 function cases use --no-inline. New tests include nested branches/calls, 16-function chain, nine-local register preservation, deep expression spill, unsigned boundaries and unselected modulo trap. No formal proof or new sanitizer certification.

## Benchmark

Intel Xeon Platinum 8573C, Linux x86-64, GCC 14.2 / Clang 17; pinned CPU, 20M iterations, seven interleaved runtime samples, five build samples, two warmups. Same eight-byte binary I/O, exact checksum on seven input sizes and all timed samples. All variants execute equivalent recurrence through mix, step and work; C inline permits all three to inline, Fırın only inlines simple leaf mix. Raw local JSON SHA256 bcdc05241a5b04364da5ab86e415c75087d981dd1ed196cbd1ddb83711435034.

| Variant | Median runtime ms | Median compile ms | Executable bytes |
| --- | ---: | ---: | ---: |
| Fırın v4 default | 46.971 | 2.590 | 666 |
| Fırın v4 no-inline | 62.445 | 2.566 | 668 |
| Fırın v4 no-opt | 74.617 | 2.675 | 715 |
| GCC C inline | 32.295 | 51.460 | 16008 |
| GCC C noinline | 62.610 | 48.447 | 16096 |
| Clang C inline | 32.152 | 61.258 | 16032 |
| Clang C noinline | 57.776 | 59.791 | 16120 |

Checksum 019282789330fc7f. Optimized Fırın is ~37.1% lower median time than no-opt but ~46% slower than fully inlined Clang C. No-inline is near GCC and slower than Clang in this workload; distributions overlap in parts. Size comparisons do not equalize libc, runtime features or hardening. No cross-host comparison with prior v3 medians, no strict Rust parity claim. Next: generalized inlining with effect/cost constraints, stronger CFG verification and broader benchmark coverage. No production merge.

# Fırın v5 — bounded symbolic inlining (research)

Independent .stc -> verified typed stack IR -> direct Linux x86-64 ELF64. C17 bootstrap compiler; no external source-language compiler or linker invoked by the native compilation path. Preserve v1–v4 and legacy Evo. Language semantics unchanged from v4.

## New Tarçın passes

- Symbolically evaluate straight-line functions using pure, total wrapping u64 arithmetic (+, -, *, XOR), local loads/stores and final return. Earlier eligible calls can already have been inlined. No control flow, I/O, modulo/traps or unresolved calls may remain in a symbolic template. Parameters and locals are independent values.
- Substitute only immediate local/literal argument sequences. Never duplicate or discard side-effectful argument evaluation or reorder it. Unknown or ineligible patterns keep the original ABI call. Remap verified branch targets and initialization boundaries; do not inline across an interior branch/prefix target.
- Budget: at most 64 IR operations per template, 256 added IR operations per body, existing IR limit and expression stack limit. Fall back when the budget or stack headroom is insufficient. Verify before and after the transformation. This is a bounded optimization, not a general SSA optimizer or a formal equivalence proof.
- Extend loop-literal pooling to callee bodies. Determine pool registers before the prologue, preserve used local/pool registers across general calls and restore them on return. Existing fast leaf call ABI unchanged. Range-based modulo proofs still restricted to main.
- --no-inline disables symbolic and leaf inlining but retains other optimizations. --no-opt disables both.

## Reproduce

From this directory with v4 sibling present:

```sh
python3 test_v5.py
FIRIN_NO_INLINE=1 python3 test_v5.py
FIRIN_NO_OPT=1 python3 test_v5.py
CC=clang python3 test_v5.py
CC=clang FIRIN_NO_INLINE=1 python3 test_v5.py
CC=clang FIRIN_NO_OPT=1 python3 test_v5.py
python3 bench_v5.py
```

2026-12-06 local GCC/Clang six runs passed 639+783+276+207+124 = 2,029 cases per run, 12,174 logical case executions. In no-inline mode inherited v1/v2 suites run default optimization, v3–v5 function cases use --no-inline. Extra local GCC UBSan (undefined behavior sanitizer, abort on error) optimized run passed 2,029 cases. Includes duplicated/dropped parameters with I/O, traps in otherwise unused expressions, branch remapping, deep expression stack fallback, template growth fallback and caller/callee pool-register preservation. No ASan/formal proof or comprehensive production safety acceptance.

## Exact benchmark evidence

Same Intel Xeon Platinum 8573C Linux x86-64 host, GCC 14.2 and Clang 17, CPU affinity 0, 20M iterations, 7 interleaved runtime samples, 5 build samples, 2 warmups; full 8-byte output verified on 7 input sizes and all timed samples. V4 and V5 were rebuilt and remeasured in the same experiment. Native disassembly of v5 default has one remaining call (main to work), with the hot nested calls removed. The work function's control flow is not itself inlined.

| Variant | Runtime median ms | Compile median ms | Bytes |
| --- | ---: | ---: | ---: |
| Fırın v4 | 51.090 | 2.864 | 666 |
| Fırın v5 default | 30.839 | 2.759 | 682 |
| Fırın v5 no-inline | 61.408 | 2.634 | 668 |
| Fırın v5 no-opt | 75.708 | 2.748 | 715 |
| GCC C inline | 33.951 | 54.942 | 16008 |
| GCC C noinline | 65.636 | 55.704 | 16096 |
| Clang C inline | 33.478 | 64.262 | 16032 |
| Clang C noinline | 58.819 | 64.050 | 16120 |

Checksum 019282789330fc7f. V5 default median 39.64% lower than v4; 30.839 ms vs fully-inlined C 33.478–33.951 ms. Overlapping sample ranges and shared host preclude strict C/Rust parity acceptance; one algorithm only. Native output grows by 16 bytes compared to v4. C executables contain libc-linked startup and different features/hardening. Compile time is source-to-executable with host compiler already built.

Exact tested v5 compiler blob 763f42aefd97f2441cf1dee40d7e092e1f2830cc; SHA256 bd7571bcf222fec472774c9d74d5c584303861835b2a394f7a43ac911dcf0c0e. The raw JSON script recorded v5 source/workload/reference/script hashes but omitted the v4 source hash; supplemental exact v4 blob db3e1f6f292a41d70300bb7b34ff03a1d97222a9, SHA256 daf2fed0a9c45f26f212b76934dc7b9fab71cd5487a9ac629b1b7a10312f3876. Raw JSON unchanged, SHA256 d240bebd14d16ac4eff57b6028d4133284ff397359062e55d86be727a5789291. New native hosted conformance is separate.

Next: bounded early-return/control-flow support and stronger CFG validation, then explicit memory/data types. Extend comparative benchmarks beyond this recurrence. No recursion, public ABI, Windows backend, ownership proof or production merge.

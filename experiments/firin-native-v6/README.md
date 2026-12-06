# Fırın v6 — early returns and bounded control-flow verification (research)

Independent .stc -> verified typed stack IR -> direct Linux x86-64 ELF64. C17 bootstrap host, no external source-language compiler/linker invoked when compiling .stc. Prior v1–v5 and legacy Evo preserved. Not production-ready.

## Language and verification

- Return u64 from anywhere in a function body (including nested branches and loops). A final unconditional return is no longer syntactically required if all reachable paths return or do not terminate. No guarantee that a program terminates.
- The parser adds a synthetic END_BODY marker. The verifier validates all stack operations/locals/branch targets and walks the reachable CFG before and after symbolic inlining; reaching END_BODY fails compilation. The unreachable marker emits UD2 defensively. Conditional edges are conservatively considered reachable regardless of constant values. All syntactically present code, including unreachable statements, is type checked; unsupported statements still fail.
- break and continue transfer to the exit or condition of the innermost while, in main and functions; outside a loop they are rejected. No labels. Declarations remain confined to the prefix; functions still call earlier definitions only, without recursion. No public ABI, new data types, I/O in functions, or memory ownership proof.
- Tarçın extends bounded pure assignment-diamond if-conversion to return diamonds. Both arms must be total nontrapping leaf arithmetic, no extra incoming branch, with the exact verified shape. CMOV selects the result before the common callee register restoration/return. No speculative modulo, I/O, arbitrary calls or effects. Existing symbolic inlining remains conservative; branch-dependent return bodies are not generalized inline templates.

## Reproduce

```sh
python3 test_v6.py
FIRIN_NO_INLINE=1 python3 test_v6.py
FIRIN_NO_OPT=1 python3 test_v6.py
CC=clang python3 test_v6.py
CC=clang FIRIN_NO_INLINE=1 python3 test_v6.py
CC=clang FIRIN_NO_OPT=1 python3 test_v6.py
python3 bench_v6.py
FIRIN_CASE=early python3 bench_v6.py
```

The benchmark requires the sibling v5 directory. V6's copy of the v4 regression suite replaces its formerly rejected early-return example with a genuine fallthrough error; original v4 remains intact. 2026-12-06 local GCC/Clang six modes passed 639+783+276+207+124+227=2256 cases each (13,536 executions). GCC UBSan optimized additional 2,256 passed. No-inline inherited v1/v2 suites run normally, v3–v6 function suites disable inline. Tests include partial-return rejection, all-branch returns, nested loop transfers, preserved locals, unselected/unreachable traps and 72 comparison/operator/boundary return-diamond cases. Not a formal equivalence or safety proof.

## Exact local benchmarks

AMD EPYC 9V74 Linux, GCC 14.2 / Clang 17, pinned CPU, 20M iterations, seven shuffled interleaved samples, five build samples, two warmups. Each workload checks full binary I/O equality at seven input sizes and every timed execution. Both v5/v6 sources hashed in final raw reports. Early workload uses different but equivalent .stc syntax in v5 (temporary local then final return) and v6 (two early returns), thus not a pure compiler-version comparison. Nested workload uses identical .stc.

| Variant | Nested median ms | Early median ms |
| --- | ---: | ---: |
| Fırın v5 | 28.964 | 67.624 |
| Fırın v6 default | 28.930 | 54.680 |
| Fırın v6 no-inline | 65.515 | 51.836 |
| Fırın v6 no-opt | 105.178 | 143.869 |
| GCC inline | 30.092 | 29.891 |
| GCC noinline | 57.924 | 30.265 |
| Clang inline | 30.289 | 28.205 |
| Clang noinline | 52.616 | 29.748 |

V6 nested output 688 bytes, compile median 1.986 ms; early output 528 bytes, compile median 2.055 ms. Early prototype before return-diamond optimization gave 129.860 ms on a separate run; final median 54.680 ms, substantial but not controlled paired attribution. Final V6 early is ~19.1% lower median than V5 equivalent, still ~1.94x Clang inline. Nested medians effectively equal; no universal C/Rust parity. Shared host and overlapping ranges. C binary features/hardening not equivalent.

Exact source blob 3ffbdf4f3436ddf837c5101e434d8003c86d2f1f, SHA256 13704acaa1b520833f115348f735ae963d665b2b682ef9bc152b759824c7c9ec. Raw benchmark JSON blobs verified byte-for-byte against local:
- Nested: 4a48e747a3443e3faeb920bed433731a0c867849, SHA256 b22f15827e4854ee68fb9bf64637b7e0e90e4b3b258c8a2c4db94a0d3b3eac77, checksum 019282789330fc7f.
- Early: f82eeec74cda457e78fc81db6d5ff3e167f8db0d, SHA256 481361771b4024d367aef5c6a1faeb418c65c115a546338ff85ceb97931aa54f, checksum 701c60cd3852aebc.

Next: optimize branch-return call ABI, add explicit data types and broaden conformance. No production merge or parity acceptance.

# Fırın v2 — native modulo and generalized range proof (research)

Independent .stc -> typed stack IR -> x86-64 machine instructions -> ELF64. Based on v1, which is preserved. No evo, generated Rust, external compiler/linker invocation during source compilation, or mandatory application runtime. C17 remains the bootstrap host language. Linux x86-64 only; fixed-address ELF, bounded local/IR limits; no functions/ownership or production claim.

## Changes

- Unsigned 64-bit modulo, precedence equal to multiplication; zero divisor exits 75, dynamic divisor uses hardware DIV. No speculation of potentially trapping modulo in conditional conversion.
- Constant power-of-two divisors use masks. Other full-width constant divisors use high-half reciprocal multiplication plus at most one correction.
- Small immediate arithmetic instructions and loop literal hoisting into unused local registers.
- General bounded affine recurrence invariant: for each local, require literal initialization within [0,m) and every subsequent write to match (x*a+b)%m with the same modulus, checked (m-1)*a+b <= INT32_MAX. Reject any unproven store, initializer, overflow bound or mismatched modulus. No hardcoded benchmark constants. A smaller reciprocal multiply/shift is emitted only when U*(ceil(2^k/m)*m-2^k)<2^k and product fits u64. Otherwise full-width path. No-opt retains baseline hardware division.

## Reproduce

From this directory: `python3 test_v2.py`, `FIRIN_NO_OPT=1 python3 test_v2.py`, `CC=clang python3 test_v2.py`, `CC=clang FIRIN_NO_OPT=1 python3 test_v2.py`. Native benchmarks: `FIRIN_REPS=7 FIRIN_BUILDS=3 python3 bench_v2.py`. Script measures v1/v2, optimized/unoptimized, C/C++ GCC/Clang on exact equal binary I/O. Each timed output verified. v1 does not support modulo. Separate broad harness benchmarks true Fırın v2 against multiple ecosystems on the positive bounded modulo workload at 1M/10M; Fırın and C rows use binary I/O, other language adapters decimal, startup included. No claims of identical runtime features or general language superiority.

## Local evidence 2026-12-04

GCC 14.2 and Clang 17, optimized/unoptimized: 639 inherited + 783 new cases per run, 5688 total case executions. Covers full-width modulo and dynamic/constant equivalence against Python, boundaries, zero divisor, unselected traps, nested spills, randomized recurrence and rejected invariants. Source blob ab37202f3a965069135bbbebd34388c821ea4a85. This is not a formal memory-safety proof.

AMD EPYC 9V74 Linux x86-64, 20M iterations, 7 interleaved samples, 3 build samples, CPU affinity 0. Local benchmark source SHA256 edab4a9640865692d8e980a6f1f4049fb3de25f4a2710548458591d5f239e8d9. Full raw local JSON SHA256 1c13e72cada0f236d09e33810087d93417dc892e8065b040d88b17b13fbbe4ff (local evidence archive). Runtime medians ms:

| Variant | arithmetic | branch | modulo |
|---|---:|---:|---:|
| Fırın v1 optimized | 29.485 | 28.614 | unsupported |
| Fırın v2 optimized | 30.929 | 29.128 | 69.339 |
| Fırın v2 unoptimized | 30.235 | 103.030 | 80.330 |
| C GCC O3 | 31.136 | 29.885 | 80.641 |
| C Clang O3 | 30.909 | 28.343 | 74.942 |
| C++ GCC O3 | 30.545 | 31.847 | 81.701 |
| C++ Clang O3 | 33.045 | 29.887 | 78.475 |

Modulo output 396 bytes vs libc-linked C 16008/16032, not equivalent hardening/features; median source-to-executable 2.230 ms vs 34.909/49.013 ms. Prior two workloads do not demonstrate improvement; shared host/noise and limited sample count require additional evaluation. No Rust parity acceptance or production merge. Hosted evidence is separate and must be inspected on exact head.

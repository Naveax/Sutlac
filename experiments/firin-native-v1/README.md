# Fırın v1 — typed IR and direct native compiler research

Status: experimental bounded subset, not a stable language or production compiler. Extends the original seed in a separate directory; the original print/exit experiment is preserved. No changes to the legacy Rust workspace, existing P0 tasks or language specification. Linux x86-64 only. C17 is the temporary compiler implementation language; emitted programs use machine instructions and Linux syscalls, not C, Rust, external compiler/linker or a language runtime.

## Reproduce

```sh
cd experiments/firin-native-v1
cc -std=c17 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -pedantic -O2 firin_v1.c -o firin-v1
./firin-v1 smoke.stc -o smoke
python3 -c 'import struct,subprocess; r=subprocess.run(["./smoke"],input=struct.pack("<Q",100),capture_output=True,check=True); print(r.stdout.hex())'
python3 test_v1.py
FIRIN_NO_OPT=1 python3 test_v1.py
CC=clang python3 test_v1.py
CC=clang FIRIN_NO_OPT=1 python3 test_v1.py
CC=gcc python3 bench_v1.py
CC=clang python3 bench_v1.py
```

Expected smoke checksum for input 100: `dddf8092cc6bf2fa` (eight little-endian bytes). Use a new output name for repeated manual compilation; existing files are never overwritten. `--no-opt` after output disables the peepholes. Python is only used for development tests and measurement; cc is needed to bootstrap the host executable. The generated executable has no dynamic interpreter or runtime dependency but needs a Linux x86-64 kernel. The host compiler itself uses libc/POSIX.

## Research language contract

A program has a declaration prefix of zero to nine `let name = expression` statements, zero or more body statements, then one final `exit expression`. Newline-separated statements; ASCII identifiers (max 63 characters); no comments, string literals or Unicode in this slice. Prefix declarations are initialized in order; no shadowing, forward references, nested declarations or early exits. `set` changes a declared local. `while comparison ... end` and `if comparison ... [else ...] end` nest; `write64 expression` writes exactly eight little-endian bytes. `input64` reads exactly eight bytes with a single syscall; short/failed I/O exits 74 if the process survives the syscall. Signals are OS behavior. `exit` exposes the low 8 bits of a u64 value as OS exit status.

Unsigned 64-bit integers, wrapping arithmetic, decimal literals checked for overflow. Precedence (high to low): parentheses/atoms, multiplication, addition/subtraction, XOR, single unsigned comparison (`<`, `==`, `!=`). Binary arithmetic is left-associative. Comparison produces a distinct IR bool; conditions require bool, arithmetic/variables/I/O/exit require u64. Expression evaluation is left-to-right. No division, pointers, functions, user allocation, floating point, module system, strings, ownership or concurrency. Limits: 64 KiB source, 8192 IR instructions, 256 KiB generated code, 64 stack slots, nine locals and bounded nesting. Input/output errors reject rather than silently falling back.

## Compiler pipeline

Parser emits typed stack IR with source byte positions and explicit branch targets; verifier checks operand types, stack depth, local references and initial declaration loads, empty-stack branch targets and final exit. This is a structural verifier for parser-generated IR, not a general CFG dominance or ownership proof. Codegen uses nine local registers, five expression registers and bounded stack spills; I/O preserves live temporaries. Direct x86-64 encoding and ELF64 writer produce an RX load segment plus a non-executable RW GNU_STACK. Fixed-address ET_EXEC, no PIE/ASLR or production hardening claim. No external compiler is invoked by source compilation. No process trace or formal safety proof; implementation language is C.

Initial Tarçın research passes: same-local small immediate arithmetic update, comparison/conditional-branch fusion, and conditional-move conversion of a bounded pure if/else assignment diamond. The last pass requires two pure, nontrapping leaf arithmetic arms writing the same local, no I/O, no incoming branch into the replaced region other than the original JZ. Both arms read old values before one result is selected. Verified IR only; `--no-opt` remains a differential control. Optimizer is not a general production optimizer.

## Local conformance evidence

2026-12-03, Linux x86-64: GCC 14.2 and Clang 17, optimized and unoptimized compiler modes: each 639 executed logical cases (including deterministic paired reruns, 200 seeded invalid byte strings, negatives and independent Python arithmetic/loop checks). GCC UBSan with abort-on-error additionally passed 639 cases in optimized mode. Original seed separately passed 124 cases. No ASan, broad fuzz campaign, hosted compiler-specific CI, cross-platform or formal proof. Exact sources and raw samples are retained here.

## Exploratory benchmark

Two runtime-input-dependent workloads of 20,000,000 iterations, full 64-bit checksums checked on five input sizes and every timed run. CPU affinity pinned to one permitted logical CPU, randomized interleaving, two warmups, 11 runtime samples and 7 compile samples per variant per workload. Timing includes process startup and I/O. Host: AMD EPYC 9V74, Linux 6.18.64. C references use `-O3 -std=c17` and ordinary libc executable linking; Fırın is prebuilt and the timed operation is source-to-executable, not building the compiler itself. Do not interpret binary-size comparisons as equal feature sets or equivalent hardening. Shared host and overlapping ranges make small timing differences inconclusive. No Rust toolchain available in this local environment; strict repository Rust parity gate remains untested, not PASS.

| Host compiler | Workload | Fırın optimized median ms | Fırın no-opt ms | C -O3 ms | Fırın bytes | C bytes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GCC | arithmetic | 30.010 | 31.008 | 31.688 | 454 | 16008 |
| GCC | conditional | 29.860 | 107.885 | 31.882 | 423 | 16008 |
| Clang | arithmetic | 30.200 | 28.823 | 29.203 | 454 | 16032 |
| Clang | conditional | 29.939 | 103.008 | 28.601 | 423 | 16032 |

Conditional if-conversion reduces measured median runtime by ~3.61x (GCC host) and ~3.44x (Clang host) relative to no-opt; arithmetic differences are inconclusive. See `benchmark_gcc.json` and `benchmark_clang.json` for all raw timings, flags, checksums and source SHA-256 metadata. These results are exploratory, not proof of universal superiority or a production acceptance gate. Next: independent review, explicit ABI/function calls, broader typed IR/CFG verification, reference Rust measurements in an authorized environment, PE/Windows research after the core is sound.

## Hosted evidence and ongoing conformance

The separate cross-language benchmark ran at exact commit `f0e4971a9424aad13ab253f0e748e9cd82846f0c` in [run 47128456375](https://github.com/Naveax/Sutlac/actions/runs/47128456375), SUCCESS. This is independent Fırın evidence, unlike legacy evo/Rust-codegen PRs #164 and #165. Full output checks passed for Fırın, C, Rust, Zig and C# on the hosted workload; no universal parity claim. The completed one-shot benchmark workflow is retired; its scripts, source, original workflow history and artifact remain available at that commit. See [benchmark evidence comment](https://github.com/Naveax/Sutlac/pull/163#issuecomment-7381743495).

The new `Firin native conformance` workflow tests the seed and v1 on Linux x86-64 with GCC and Clang; v1 runs with and without optimization. Exact-head checkout and compiler versions are recorded. This is a correctness gate only, not a production memory-safety proof or performance gate. New workflow acceptance must be checked on its own exact SHA.

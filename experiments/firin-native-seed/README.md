# Fırın native seed — experimental backend research

**Status: bounded experiment, not the language specification or production compiler.**
Base: `652ef5c634be0abb3f058e78738c15f501f5a64a`. The independent compiler direction is proposed in PR #162. This research lane does not alter the legacy Rust workspace or active P0 tasks.

## What this proves

A small C17 host program reads a bounded subset of SÜTLAÇ source, parses expressions and emits x86-64 instruction bytes and an ELF64 executable header directly. It does not generate C/Rust/assembly text, invoke a compiler, assembler or linker during source compilation, or link an application runtime. Generated files contain one RX PT_LOAD segment and no dynamic section or interpreter. The host compiler itself is built with a C compiler and uses libc/POSIX; this is not self-hosting or a claim of zero host dependencies.

## Run on Linux x86-64

```sh
cd experiments/firin-native-seed
cc -std=c17 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -pedantic -O2 firin.c -o firin-seed
./firin-seed hello.stc -o hello
./hello
echo $?
python3 test_seed.py
CC=clang python3 test_seed.py
```

The compiler refuses to overwrite existing outputs; choose a new output path on repeated runs. Expected output: Hello, SUTLAC! followed by newline; exit status 13. Python is a test harness only.

## Seed grammar and semantics

Zero or more print statements, followed by one required exit expression. Statements are newline-separated; blank lines and horizontal ASCII whitespace are permitted. Print accepts printable ASCII strings and escapes for newline, tab, quote and backslash. No implicit newline; a single write syscall reports short/error writes with status 74 if the process survives the syscall (signals such as SIGPIPE remain OS behavior). Exit expressions support unsigned 64-bit decimal literals, parentheses, +, -, *; multiplication precedes addition/subtraction, binary operators are left associative. Runtime arithmetic wraps modulo 2^64. The OS exposes the low eight bits of the exit value. Literal overflow is rejected. These are research semantics, not final language decisions.

Input and output code are bounded to 64 KiB; expression nesting is bounded to 64. NUL, unsupported input and unsupported syntax are rejected before creating output. No general variables, functions, control flow, memory ownership, Unicode identifiers, AST/HIR/MIR, optimization, object linking, PE, Mach-O, ASLR/PIE, production hardening or self-hosting yet. A fixed-address ELF is deliberately minimal research, not the production output policy. The host C code is not a proven memory-safe implementation.

## Local evidence, 2026-12-03

Linux x86-64, GCC 14.2.0 and Clang: 124 logical cases passed independently with each host compiler (8 deterministic paired cases, 100 seeded arithmetic cases, 15 negative cases and one output-preservation case). Test harness compiles with warnings-as-errors, uses empty PATH during Fırın and generated executable runs, checks ELF headers and observable stdout/exit status. readelf inspection: ELF64 x86-64 ET_EXEC, entry 0x400078, one RX load segment, no dynamic section; sample size 253 bytes. Initial RIP-relative string offset was incorrect, fixed from 29 to 32 and retested. No process tracing, formal proof, fuzz/sanitizer certification, cross-platform run, or runtime parity benchmark was performed. This is local experiment evidence, not hosted CI acceptance.

Exact tested Git blobs:
- firin.c: 01b0ff95df803a2256d9bfbbbfb6883a522e2878
- test_seed.py: 9f53701a2c644e339daced44fef2bc34330e9427

Next: independent review and bounded semantic specification; add a typed IR and its verifier before expanding to locals/functions and a hardened backend. Compare direct emission with established backends before selecting a production architecture. Preserve the legacy reference and strict correctness-first performance gate.

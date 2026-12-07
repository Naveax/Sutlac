# Fırın v9 — unsigned fixed-width types and dead-function elimination

Independent research compiler: .stc -> verified typed IR -> direct Linux x86-64 ELF. Earlier v1–v8 and legacy Evo preserved. No production claim.

## Semantics

- u8, u16, u32 and u64 are distinct unsigned types. bool remains distinct. Numeric literals still have type u64; annotations and function signatures support all unsigned widths.
- Explicit casts u8(expr), u16(expr), u32(expr), u64(expr) accept unsigned values only. Narrowing retains low bits; widening zero extends. No implicit conversion, no bool-to-integer cast. Example: let x:u8=u8(255); on a later line set x=x+u8(1) yields zero.
- Same-type unsigned +, -, *, XOR wrap at the declared width after every operation. Same-type modulo uses unsigned remainder, zero divisor exits 75. Ordering is unsigned; equality/inequality require the same type and also support bool. Input/output and exit remain u64; use explicit widening when needed.
- ABI slots remain 64 bits with canonical zero-extension. Integer operations on narrow types use 32-bit x86 instructions, and u8/u16 truncate afterward. Optimized literal casts fold before emission. The verifier recomputes arithmetic width before and after inline IR transformation. Existing full-width immediate, CMOV and reciprocal patterns cannot skip narrow wrap. Typed cast templates preserve argument effects and existing budgets.
- After verifying every body (including unreferenced ones) and inlining, mark the transitive closure of all syntactic CALLs from main. Optimized output omits unreferenced function bodies; --no-opt retains them. Conservatively keep calls in unreachable code. No external ABI or recursion yet.

## Validation and benchmark

V8 exact head 6437ddb03d31aa7ecc53a2b8a35804e0a719e103 has all three CI workflows SUCCESS. V9 uses inherited suites plus unsigned boundaries, random arithmetic/casts, cross-width rejection, zero-divisor-after-truncation, call and spill preservation, and dead-function size/effect checks. Run python3 test_v9.py with CC=gcc or clang and normal/no-inline/no-opt modes. Hosted verification pending on exact V9 head; no local test claim.

FIRIN_CASE=nested|early|predicate|width python3 bench_v9.py (choose one case). Same-host 20M iterations, seven shuffled pinned-CPU process timings, seven input sizes and every timed output verified. First three cases compile identical STC in v8/v9. Width compares v9 native u32 against v8 equivalent u64 arithmetic with modulo 2^32 and C/Rust u32. All use matched 8-byte binary I/O. Build times exclude bootstrap compiler build. Raw JSON reports archived in the new hosted workflow. The completed v8 one-shot benchmark workflow is retired, with history/artifacts preserved.

Deferred: signed integers (separate overflow/remainder/ordering specification), checked casts, arrays, memory/ownership, fast predicate ABI, public ABI, production hardening, self-hosting. No general performance superiority or production merge.

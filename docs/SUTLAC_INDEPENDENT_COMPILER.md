# SÜTLAÇ — Independent compiler direction

Date: 2026-12-03  
Status: **user-directed product goal; full implementation architecture proposed.** A bounded direct native Fırın research prototype exists on [PR #163](https://github.com/Naveax/Sutlac/pull/163); not a production compiler.

## Direction and authority

SÜTLAÇ is to be designed as a new, standalone programming language with its own compiler (Fırın), not as a permanent Rust source generator, Rust dialect, macro library, or wrapper around Cargo.

The Rust Evolution experiment remains a historical implementation, a useful reference and a regression corpus. Preserve its source, tests, benchmark results and current P0 work. This direction changes the target architecture, not the already implemented v0 specification. Existing `docs/DECISIONS.md` D-002 and the old Rust-backed pipeline continue to describe the legacy implementation; they are not a requirement that the new compiler emit Rust. The earlier vision/archive and multilingual proposal #161 must be read in this light. No destructive migration or crate renaming is authorized by this document.

## Independence boundary

- SÜTLAÇ owns its grammar, semantic specification, type system, ownership/borrowing rules, effect/cost model, module rules, diagnostics and versioned intermediate representation.
- Fırın must be able to compile supported native SÜTLAÇ programs without generating Rust source or invoking rustc/Cargo. The eventual packaged native compiler should not require a separately installed Rust development toolchain.
- The implementation language of the initial compiler is an open engineering decision. Writing the bootstrap compiler in Rust, C++, C or another host language does not make SÜTLAÇ a dialect of that language.
- Reusing a well-tested machine-code backend, object writer, linker, OS ABI or platform SDK is compatible with language independence. Do not confuse owning a language with reimplementing every tool or CPU instruction encoder.
- Backend selection is pending evidence: evaluate LLVM, Cranelift and a bounded direct backend against target coverage, safety, deterministic output, build latency, runtime quality, licensing and maintenance. Do not freeze a backend without a reviewed experiment.
- Native linking requirements, OS libraries and optional runtime dependencies must be declared. An independent compiler is not a promise of zero external dependencies on every platform.
- Legacy interop or optional translation into other languages is allowed as tooling; it is not the default native compiler pipeline.

## Proposed compiler pipeline

```mermaid
flowchart TD
  S[SUTLAC source .stc] --> H[Hamur lexer parser]
  H --> A[AST and source spans]
  A --> T[Firin name and type resolution / HIR]
  T --> V[Ownership effects and cost verification]
  V --> M[Typed SUTLAC MIR / control flow]
  M --> O[Tarcin verified optimizations]
  O --> L[Target lowering and machine code backend]
  L --> B[Object files and linker]
  B --> N[Native executable or library]
  O --> W[Future WASM and GPU backends]
```

### Semantic contract before code generation

Tarif defines semantics independently of the host and backend: integer widths/overflow, evaluation order, initialization, moves, lifetimes, aliasing, error/panic behavior, ABI/layout, concurrency and unsafe boundaries. HIR/MIR are versioned internal representations with explicit types, control flow and source maps. Verify IR before and after optimization. Backends are not trusted to supply ownership checks absent from Fırın. Unknown constructs and unsupported targets must fail explicitly, never silently fall back to the old Rust pipeline.

Pirinç is a new standard-library surface; Süt is an optional runtime for features that explicitly require one. A minimal native program should not silently bring in a VM, GC, hidden allocation or unrelated runtime services. Hamur locale packs and syntax adaptations map to the same semantics, not independent compilers. Kazan migration, Kaşık package resolution, Köprü interoperability, Usta suggestions and Mutfak are consumers of defined compiler interfaces, not replacements for the compiler.

## Proposed native toolchain interface

All commands below are design targets, not implemented commands or installation instructions.

```text
sutlac new hello
cd hello
sutlac check
sutlac build --release
sutlac run
sutlac test
sutlac fmt --check

firin check src/main.stc
firin build src/main.stc -o hello
firin emit-ir src/main.stc
firin emit-obj src/main.stc -o hello.o
```

The standalone `firin` executable is the compiler; `sutlac` is the user-facing toolchain driver. Proposed direct tool names include `kasik`, `kazan`, `tarcin`, `kepce`, `terazi`, and `elek`; exact argument schemas, permissions and exit codes need separate specifications. Project metadata: `sutlac.toml`, `sutlac.lock`, `src/*.stc`. The compiler should expose machine-readable diagnostics and deterministic artifact metadata.

## Staged delivery and acceptance

| Stage | Deliverable | Required evidence before claiming support |
| --- | --- | --- |
| N0 | Inventory legacy corpus; independent language specification and backend experiment plan | Preserve exact baseline; document supported semantics and unresolved decisions |
| N1 | New lexer/parser, AST, source spans, typed HIR | Positive/negative grammar tests, deterministic diagnostics, fuzzing |
| N2 | Independent type/name/ownership/effect analysis and verified MIR | Soundness-oriented negatives; IR verifier and reference semantic tests |
| N3 | Minimal native backend and object/link integration on one selected host target | Compile and run actual .stc arithmetic/functions/control flow without Rust source or rustc invocation; inspect artifacts and subprocess trace |
| N4 | Core types, memory model, records, modules and minimal Pirinç | Differential/reference tests, overflow and ABI tests, no hidden cost, Rust parity gate where equivalent |
| N5 | Cross-platform CLI/toolchain distribution | Clean-machine install/run tests without Rust SDK; exact dependency/SBOM reporting, reproducible builds, Windows/Linux/macOS support only after each passes |
| N6 | Optimization, multilingual frontends, interop and package/migration tooling | Backend conformance, Unicode security, source round trips, native performance, permission isolation |
| N7 | Self-hosting feasibility and bootstrap | Only after stable enough language subset; stage0 host compiler builds stage1, stage1 builds stage2; reproducible/semantic equivalence, provenance and independent validation |

First implementation milestone: a tiny real native compiler for a bounded language subset, not a giant multi-backend rewrite. A reference evaluator may be used for testing but is not the native production runtime. Self-hosting is a later target, not a prerequisite for independence. Cross-platform and GPU work must not precede semantic correctness.

## Non-negotiable acceptance

- No false support claims: documentation and prototypes are not a working independent compiler.
- Native correctness first; preserve the existing strict Rust parity-or-better gate for equivalent workloads under controlled conditions. Keep raw evidence and treat noisy results as inconclusive.
- Prove independence with process traces and artifact inspection; merely changing a binary name or wrapping rustc is not success.
- Preserve the existing prototype and all evidence; changes to current P0 execution are separate from this design lane.
- No automatic execution of untrusted package build scripts or AI suggestions; source and compiler inputs are untrusted.
- No mandatory host-language source generation or implicit managed runtime for native core.

Next action: see [NEXT_ACTION](NEXT_ACTION.md) for the exact independent prototype head and conformance gates. Review the bounded typed IR and native codegen before expanding semantics/functions. Legacy #164/#165 benchmarks are not Fırın evidence.

# SÜTLAÇ — Final 10/10 engineering roadmap

Updated 2027-01-02. **Target architecture and acceptance plan, NOT implemented functionality.** The living execution checklist remains [issue #1](https://github.com/Naveax/Sutlac/issues/1). This roadmap extends it; legacy Phase 0–7 below are retained for traceability. Current language semantics remain implementation-backed in LANGUAGE_SPEC_V0.md; PROJECT_STATE, NEXT_ACTION and exact PR/CI evidence govern active work. The old immediate queue is historical, not an instruction to restart bootstrap.

## 1. Baseline and priorities

- Main verified at `37df12bce3e939ae407936491708c31b0eb734fa` (push CI 47886900784 successful); legacy Rust-generating frontend remains a separate compatibility lane.
- Native Fırın V128 is an experimental candidate, draft [#303](https://github.com/Naveax/Sutlac/pull/303), candidate `aeb5aac98d8c15711bb9669b48bef6d4c7681db6`. Its PR record says canonical independent 292/2700 remains NO-GO; do not interpret the ratio as general language speed or a release verdict. On exact SHA, V128 candidate run 48287928421 and general CI 48287929335 were successful; V117 native startup layout/artifact verification run 48287931100 failed. No blanket green or promotion claim. Reconcile raw evidence, check failure, record exact runs and preserve negative results before adoption.
- Research direction: direct verified machine code plus general-purpose typed semantics, independent native toolchain, one semantic core with multiple source presentations, explicit costs, no mandatory GC/VM; retain Rust backend as oracle/fallback until equivalent native gates pass.
- Do not chase an arbitrary compiler version number. Default task ordering prioritizes working language vertical slices and real programs over additional isolated optimization variants; maintain a bounded separate optimizer research lane. Never weaken the existing safety, zero-cost, correctness or runtime contracts.
- Classify each feature as Core, Profile/Capability, Library, Optional Runtime, Backend or Tooling; no domain-specific grammar by default. Proposed syntax and KPIs require RFCs; no unsupported features in current spec.

## 2. Milestones and dependency graph

M0 evidence reconciliation → M1 semantic core → M2 native ownership/backend + M3 effects/verification + M4 build/DX (independent slices after suitable interfaces) → M5 standard library/concurrency + M6 platform/interop → M7 Alpha real applications → M9 stable production. M8 is a separate, optional expansion track **not on the Alpha/1.0 critical path**. GPU/Ocak is explicitly BLOCKED by MANTI/Fırın readiness and maintainer approval. Independent research may proceed without blocking unrelated work; no promotion without its own evidence.

### Release scope and scope-control policy (maintainer clarification)
- **P0 CPU-first:** deliver a usable, independently native, safe general-purpose language before building specialized ecosystems. The 0.1 Alpha scope is the smallest demonstrable native vertical slice: typed core, sound supported ownership subset, functions/modules/basic collections, CLI/build/test, minimal IO, declared native target(s), documented limits and reproducible examples. Advanced effects, tooling, concurrency, additional OS targets and package functionality can enter incrementally only with validated interfaces; Alpha does not require all M1–M6 stretch features.
- **1.0 core:** complete the agreed supported language semantics, compiler, safety, usable standard library, package/build/test workflow and declared CPU platform tiers with evidence. Freeze the precise release feature matrix in an RFC; do not require broad optional domains or self-hosting for 1.0. The 10/10 scorecard applies to this declared scope, not number of domains. A blocked out-of-scope GPU feature is neither a PASS nor a failed core release criterion.
- **Optional/post-core:** native GPU compute, GPU-backed UI, ML training, game engine, mobile, bare-metal, distributed runtime, broad automatic migration, advanced IDE/studio and multi-syntax beyond the core can ship as independent profiles/tools after their own gates. Basic FFI and platform boundaries should remain extensible, not pre-implement those systems.
- Scope guard: for each new feature state the user problem, dependency, ownership of maintenance, cost class and smallest acceptance test. No new isolated optimizer variant when it displaces a core release blocker; stop experiments with no repeatable benefit or worsening complexity. Keep research branches separate, preserve failed evidence and avoid speculative abstractions. Optimize proven hot paths only; favor simple implementations with an independent oracle.
- Add explicit typed-IR, ABI and module-format versioning/compatibility; ensure deterministic clean builds, atomic artifacts, stable diagnostics and malformed-input robustness. Fuzz semantic boundaries and link/load failure paths. Keep bootstrap reproducible; self-hosting is a later optional milestone, not a prerequisite.

### M0 — Reconcile and freeze the research baseline (P0)
- [ ] Inventory stable main, active/obsolete experiment PRs and exact CI; reconcile README/PROJECT_STATE/NEXT_ACTION against V128 and subsequent evidence, not stale V46 pointers.
- [ ] Establish accepted native baseline, differential interpreter/scalar oracle, reproducible release/benchmark manifest; distinguish successful candidate workflow from accepted optimization.
- [ ] Root-cause failed startup/artifact workflow and remaining canonical runtime failures; preserve old result and independent no-training holdout. Consolidate accepted passes only after exact-SHA regression tests; leave unproven candidates opt-in.
- [ ] Freeze core semantic/IR/backends RFC boundaries, dependency graph, ownership failure matrix and benchmark corpus; publish prioritized implementation tickets with owners/status.
- Exit: exact baseline + decision ledger, known gaps classified, clean CI for accepted lane, no speculative claim.

### M1 — General-purpose language core and Hamur (P0, Core/Tooling)
- [ ] Specify lexical, numeric (signed/unsigned, floating, overflow, shifts, NaN), UTF-8/string, equality, evaluation order, panic/error, initialization and resource/drop semantics; define portability.
- [ ] Implement typed AST/HIR/MIR/SSA, independently verified IR, source spans, control flow, functions/closures, records/enums, pattern matching/exhaustiveness, generics/traits, modules, visibility, imports, Result/Option, collections and predictable monomorphization; IR interpreter and Rust backend as differential oracles.
- [ ] One semantic core; Hamur multiple syntaxes/locales only via deterministic lossless mappings; same typed IR and diagnostics, round-trip tests, stable canonical AST; Unicode confusable handling. No syntax fork or hidden runtime.
- [ ] Compile-time code generation/metaprogramming: hygienic typed macros/derive, bounded deterministic ordinary-language evaluation, explicit resource budgets, sandboxed capabilities, source mapping and reproducible expansions.
- Exit: ≥50 representative programs, positive/negative conformance matrix and interpreter/backend differential parity; syntax/spec/IR versions explicit.

### M2 — Fırın native compiler + Tarçın + memory safety (P0, Core/Backend)
- [ ] Native move/borrow checker, inferred lifetimes where sound, explicit escape/region constraints, affine ownership, drop/RAII, generational arenas, safe mutable references, explicit shared/weak ownership and cycle handling; preserve supported legacy semantics via tests, not assumption.
- [ ] Safe allocator APIs, bounds/initialization/alignment/alias checks, provenance model, explicit unsafe and FFI contracts, memory/data-race safety tests, compile-fail suite, fuzz/sanitizer runs; no implicit refcounts/clones/allocations. No lifetime-elision feature if unsound.
- [ ] General native pipeline: function ABI, stack/heap, object layout, relocations, symbol/debug/unwind metadata, link/archive, portable target description, register allocation, instruction selection, SSA verification.
- [ ] Tarçın: validated scalar/loop/vector transforms, alias & range analysis, constant evaluation, escape analysis, PGO/LTO, function specialization, target-aware cost model, proof or translation validation where feasible; safe scalar fallbacks, feature detection, pass isolation and rollback.
- [ ] Research closed-form recurrence, superoptimization and SIMD only on semantically equivalent observable behavior; reject benchmark-special casing or unbounded compile effort. Keep strict fivefold research gate intact, separate from normal runtime parity. Do not claim general 5x from selected cases.
- Exit: independent native compiler builds and executes general programs without rustc in that path; zero known silent miscompiles, safe-subset negative tests pass, differential oracle agrees, existing Rust runtime contract holds on supported cases. External safety review before production.

### M3 — Effects, Elek verification and security (P0/P1, Core/Library/Tooling)
- [ ] Typed effects/capabilities with inferred and explicit effect sets (filesystem, clock, network, randomness, process, concurrency); effect-polymorphism, purity/totality rules, handler semantics, capability scope and checked mock/substitution; no untracked implicit effects. Static resolution when possible; explicitly costed dynamic handlers otherwise.
- [ ] Design-by-contract pre/postconditions and invariants with clear compile-time proof vs runtime check vs assumption distinction; enforce overflow and termination policy; verified profile uses restricted semantics and independent solver/proof checks where possible.
- [ ] Built-in unit/integration tests, property-based tests with shrinking, fuzzing, seeded deterministic replay, coverage and mutation testing; bounded state-space model checking with counterexamples, state limits and UNKNOWN rather than false proofs; temporal properties and deterministic concurrency scheduler. Explain model abstraction, no whole-program proof claim.
- [ ] Supply-chain threat model, artifact signing, SBOM, dependency auditing, security advisory process, sandboxed build/derive/test plugins, resource limits; unaudited crypto/TLS explicitly not production, prefer audited provider integration, external security audit and vulnerability remediation.
- Exit: compile-fail unauthorized effect cases, deterministic replay across supported targets, seeded injected defect corpus, explicit proof status, verified native lowering cost checks; no unsafe bypass through effect or verification features.

### M4 — Usta/Tepsi/Mutfak/Kepçe developer experience (P0/P1, Tooling)
- [ ] Incremental dependency graph down to semantic units, content-addressed cache keys including compiler/target/flags/deps/effects/environment inputs; correct invalidation, atomic publication, bounded eviction, corruption fail-closed; cold/warm/incremental check/build/test measured separately.
- [ ] Impact-based test selection with sound dependency/effect tracking; unknown dynamic effects trigger conservative rerun. Compare selected vs full suites, mutation/invalidation differential and replay; test cache not a correctness oracle.
- [ ] Language-native check/build/test/run/fmt/lint/doc/bench/cost commands, structured diagnostics JSON with stable codes/spans/fixes, rich human explanations; reliable exit codes, cancellation, machine-readable artifacts. LSP completion/navigation/rename/refactor; debug adapter, source-level stepping, profiling/coverage, reproducible crash reports.
- [ ] Usta agent skill and model-neutral API: scoped context retrieval, AST/semantic diffs, diagnostic/code-action protocol, deterministic test reproduction, bounded edit transactions, rollback, no hidden credentials or telemetry, user-authorized writes. Agents never bypass safety/CI gates.
- [ ] Semantic merge prototype (AST/typed identities, conflicts explicit, round-trip verification) and isolated branch/worktree artifact reuse; no automatic conflict acceptance, no requirement to replace Git.
- [ ] Mutfak editor/IDE integration, interactive tutorials, REPL/hot reload if semantics safe; docs generated and examples tested.
- Exit: on frozen 61k and ~1M LOC fixtures plus real projects, correct invalidation, no missed impacted tests in oracle corpus; cold/warm timings and p95 reported; fixed AI evaluation corpus and independent reproducibility.

### M5 — Pirinç, Süt and structured concurrency (P1, Library/Core/Optional Runtime)
- [ ] Standard library: strings/Unicode, numeric, collections, IO/streams, filesystem, time, randomness, serialization JSON/TOML/CBOR, compression, HTTP/network, DB/SQL bindings, CLI, logging/errors, resource management; documented memory/cost/error paths and stable interfaces.
- [ ] Structured concurrency: scoped tasks, explicit cancellation/deadlines, race/parallel/join, cleanup/error aggregation, deterministic scheduler for tests, thread-safety checks, atomics/channel APIs, async IO/backpressure. No hidden detach; optional runtimes and explicit cost.
- [ ] Production-grade robustness: malformed inputs, timeouts, resource exhaustion, cancellation races, long-running workloads, concurrency stress, statically typed API/CLI/serialization generation.
- Exit: nontrivial concurrent HTTP service, CLI and data pipeline pass conformance, fault injection, parity and resource tests; security review for externally exposed components.

### M6 — Köprü / Kaşık / Kazan and platform targets (P1, Backend/Library/Tooling)
- [ ] Linux x86-64 stable native first; Windows x86-64 PE/COFF (official Win11 support, MSVC ABI), arm64 Linux/macOS native and Mach-O, WASM browser/WASI; debug/linker/runtime compatibility and cross-compilation, exact target tier matrix. Other targets after tiers demonstrated.
- [ ] Stable versioned C ABI subset, C/C++/Rust interop with safety boundaries, Python/JS/.NET/JVM/Swift bindings where justified; ownership/error/FFI marshalling and cross-target tests.
- [ ] Kaşık package manager: manifests, lockfiles, deterministic resolver, offline cache, registries, provenance/signatures, reproducible builds, dependency license/security checks, explicit build script permissions and rollback.
- [ ] Kazan migration/import from Rust/C/C++ and eventually other languages with typed intermediate representation, behavior-preserving subset, differential test and human-review report for unsupported semantics; no magical full conversion.
- Exit: reproducible install/build on each tier-1 OS, identical outputs for defined reproducible fixtures, versioned ABI tests, dependency tamper rejection, migration corpus differential pass.

### M7 — SÜTLAÇ 0.1 Alpha: real programs before expansion (P1)
- [ ] Release an installable independently native compiler for declared targets with spec, CLI, package workflow, debugger/LSP, memory-safe supported core, target limitations and rollback.
- [ ] Build and maintain representative apps: CLI search, JSON tool, SQLite app, HTTP service, concurrent job runner, file-processing automation, WASM demo and small GUI if UI supported; run on declared targets, use real input data, compare correctness, latency, throughput, RSS, size, allocations and reliability.
- [ ] Port at least one bounded real component from an existing project (e.g. Cleaner read-only analysis or Nexowire non-sensitive utility), never replace production critical paths before gates; record migration effort and unsupported cases.
- Exit: published alpha artifacts, examples reproducible on clean machines, no critical known safety issues for supported scope, feature matrix and honest limitations. Alpha does not imply stable ABI or production readiness.

### M8 — Optional expansion profiles (POST-CORE / non-blocking)
- [ ] DEFERRED: native GUI library with layouts/widgets, text/IME, accessibility, high-DPI, animation, state management, platform dialogs; desktop + WASM where proven. Use established renderer/library integration if justified; a bespoke GPU renderer is not a core prerequisite and must not bypass the GPU block.
- [ ] Web/enterprise: HTTP/DB migrations, auth via audited libraries, observability, distributed tracing, schema/code generation, server deployment; web UI and mobile Android/iOS bindings via platform SDKs.
- [ ] **BLOCKED — Ocak / GPU compute (MANTI × Fırın).** Owner project: [MANTI](https://github.com/Naveax/MANTI); keep numerical/GPU research there, compiler/IR/target integration in Fırın, and any Sütlaç-facing API in a separate optional profile/library. Do not start GPU backend implementation in the Sütlaç core or make GPU a 0.1/1.0 gate. MANTI currently documents experimental CUDA sources without validated GPU execution; no speed claim. Unblock only after: (1) maintainer approves resumption after a usable CPU-native Sütlaç baseline; (2) MANTI validates numerical contracts, exact/approximate semantics, CPU oracle/fallback and CUDA on actual hardware independently; (3) Fırın has verified native core, versioned typed IR and explicit memory/cost contracts; (4) a focused integration RFC defines ABI/IR, data layouts, ownership, host/device transfer, synchronization, device errors, licensing and supported targets; (5) end-to-end correctness, transfer-inclusive latency, throughput, VRAM, fallback and reproducibility gates are frozen. Backend choices (CUDA/PTX, SPIR-V, etc.) are research decisions after these gates, not commitments. No mandatory GPU runtime or silent CPU↔GPU transfers.
- [ ] DEFERRED: data/ML/scientific tensor/layout/linear algebra, inference, autograd, notebooks, interoperable datasets, distributed training only after foundational support; GPU-dependent work inherits the MANTI × Fırın BLOCKED status. Independent CPU libraries remain optional.
- [ ] Games/graphics: ECS, rendering, asset pipeline, physics and profiling via libraries; embedded/no_std: deterministic resource budgets, HAL/RTOS, hardware safety, bare-metal targets. Optional actor/distributed runtime with explicit costs and failure model.
- [ ] Each domain is a profile/library/backend project, not a separate incompatible language. Real-app conformance/benchmarks and platform support matrix required; failures stay declared unsupported.
- Exit per optional profile: reference projects with maintained tests and security/compatibility/cost evidence; experimental domains do not masquerade as stable. M8 completion is not required for M9. GPU remains BLOCKED until its explicit gates pass.

### M9 — Stable 1.0 and maintenance (P0 release gates)
- [ ] Publish spec/ABI/versioning and compatibility/migration rules, deprecation policy, reproducible signed installers and packages, security response/SLA, LTS cadence, governance, contributor documentation, telemetry opt-in and license review.
- [ ] External compiler/unsafe/concurrency/package security review; fix all known critical/high release-blocking issues; long-running soak tests and cross-platform CI; deterministic releases and independent reproductions.
- [ ] Verify all ten scorecard categories within the frozen core release scope and declared CPU platform tiers; M8 optional profiles and GPU/Ocak are excluded from the core release gate. Release decision is GO only with evidence, never inferred from a feature list or a 10/10 aspiration. Unmet or inconclusive in-scope gate is NO-GO, documented with exact revisions. Do not award points or claim support for deferred/blocked work.
- [ ] Keep 5x stretch research separately tracked; do not re-label it achieved or remove original research gate. Stable scope and research ambition are distinct decisions.

## 3. Evidence-backed 10/10 scorecard

Proposed quantitative targets below are engineering acceptance goals, not measured achievements; freeze workloads/thresholds before evaluation and revise only via documented RFC, never after seeing results to turn FAIL into PASS. Each dimension is scored 0–10 against its published rubric with links to exact SHA, hardware, raw evidence and independent reproduction. 10/10 requires every dimension's hard gate PASS; no averaging away failures. Targets apply to declared supported scope.

| Dimension | Required evidence for 10/10 |
|---|---|
| Semantic correctness | Complete supported conformance matrix passes; ≥1,000 generated/differential inputs per critical family, independent oracle, 0 known silent miscompiles; fuzz campaigns with recorded CPU time/seeds and 0 unresolved release-blocking crashes. |
| Safety/security | Memory/data-race safe default within stated model, explicit unsafe/FFI inventory, adversarial compile-fail and runtime tests, external audit, 0 unresolved critical/high release blockers. |
| Runtime/efficiency | Existing strict Rust parity-or-better on every accepted ZERO case, other peers reported; real-app p50/p95/throughput/RSS/allocations/size, no hidden costs. Fivefold research gate independently retained. |
| Compiler/iteration | Compare Rust, Blood and applicable C/C++/Zig on frozen small/61k/~1M LOC plus real projects; target median incremental check/test no slower than fastest applicable peer on ≥90% of agreed cases, no persistent >20% regression on remaining accepted cases; target compiler RSS no worse than Rust in comparable scale cases. Publish build times separately, cold and warm. |
| Verification/testing | Property/fuzz/model checking and contracts with replay, coverage and injected bugs; 0 missed changed tests against full-suite oracle on frozen invalidation/mutation cases; distinguish proof, test, unknown. |
| Ergonomics/tooling | ≥50 tasks for human+AI, median tokens/LOC and completion time lower than Rust baseline without quality loss; LSP/CLI/debugger/refactor/cost tools pass reproducible integration and usability suite; compare Blood separately. |
| AI engineering | ≥200 fixed representative tasks across several models and multiple seeds: success, wall time, tokens, retries, bugs, hidden-cost and security metrics; target ≥95% correctness on declared suite and ≥20% median token or time improvement over pinned best comparable baseline without regressions on security/correctness; publish failures and confidence intervals. |
| Portability/interop | All declared tier-1 targets build/test/install and ABI suite passes, WASM validated, reproducible cross-target fixtures, FFI and migration safety suite. |
| Ecosystem/real apps | Maintained reference apps across declared profiles, package lock/offline/signature checks, vetted stdlib, docs/examples and accessibility where applicable; sustained real-world use and external feedback. |
| Production maturity | Signed reproducible releases, compatibility tests, rollback, audit/fuzz/soak, security policy, CI exact SHA, independent reviewer/benchmark reproduction and documented support. |

## 4. Blood comparison and competitive evaluation

Reference snapshot 2027-01-02: [Blood website](https://blood-lang.org/), [repository](https://github.com/anomalyco/blood). Blood is early pre-alpha; official docs describe native/WASM, compile-time ownership without lifetime parameters, typed effects, structured concurrency, incremental check/test, property/model checking, compile-time derive, native UI, HTTP/SQL, and experimental Windows support. TLS/cryptography are unaudited. Project benchmark claims are selected workloads; not a blanket language ranking.

| Area | Blood snapshot | SÜTLAÇ final target (not shipped) |
|---|---|---|
| Core and ownership | Native, compile-time ownership, no lifetime parameters | Independent native + explicit cost classes, sound ownership inference/regions/arenas, common semantic IR |
| Effects and verification | Typed effects, property/model checking | Typed effects/capabilities, contracts, replay, property/fuzz/model checking, independent IR/solver validation where feasible |
| Incremental developer loop | Incremental check/test | Semantic dependency graph, deterministic build and test caching, semantic merge, explicit cost and AI diagnostic protocols |
| Compile-time metaprogramming | Derive/code generation | Hygienic, bounded typed derive/metaprogramming and reproducible source mapping |
| Optimizer | Native performance, published specific benchmarks | Verified target-aware native transformations, SIMD, independent peer and holdout benchmarking, unchanged parity/5x research contracts |
| Platforms | Native/WASM, Windows experimental | Tiered CPU-native Linux/Windows/macOS/arm64; WASM when its gate passes; embedded optional, GPU BLOCKED pending MANTI × Fırın |
| UI and libraries | Native UI, SQL/HTTP and other libraries | CPU standard library and CLI/HTTP/SQL foundations; UI/mobile/advanced domain profiles optional post-core, optional runtime costs explicit |
| Migration and syntax | General-purpose language syntax | Hamur multi-source surface, Kazan measured migration, Köprü ABI interoperability |
| AI workflow | Agent setup and language/tooling focus | Usta neutral protocol, structured diagnostics, semantic changes, controlled multi-model tests |
| Stability | Early pre-alpha | Audited, versioned, reproducible stable 1.0 after all gates |

Do not award a numerical advantage to an unbuilt feature. For each rival comparison pin revision, toolchain, machine, target, dependency/optimization flags, workload and equivalent output; compare both idiomatic and algorithm-matched versions. Include Blood where it supports the task, Rust/C/C++/Zig and task-specific libraries as appropriate. Treat unsupported cases as N/A + coverage gap, not a win. Publish correctness first, latency/runtime/compile/test of small/large edits, resource consumption, coding-agent success/tokens and independent reproduction; no cherry-picked aggregate. Blood may evolve; refresh the snapshot at every release milestone.

## 5. Next actions and execution rules

1. Reconcile the baseline and known failed workflow, without re-running identical completed CI or editing research candidates merely to trigger CI.
2. Split M1/M2/M3/M4 into narrowly scoped RFC/implementation issues; start a smallest general-purpose native vertical slice with observable real app acceptance.
3. Progress semantics, ownership, toolchain, verification and real applications in independent work queues with dependencies; maintain one bounded optimizer research lane, freeze new isolated optimizations if they displace Alpha blockers.
4. Adopt only verified changes through focused PRs; no default promotion of experimental optimizations. Keep main stable and legacy semantic spec implementation-backed. Update PROJECT_STATE/NEXT_ACTION/DECISIONS once actual evidence/approved architectural decisions change; this roadmap alone does not change implementation status.
5. Revisit competitive scorecard at each milestone. No dates or performance guarantees without measured capacity and evidence. GPU/Ocak remains BLOCKED; cross-project status is reviewed only after its prerequisites are met, never as a reason to hold CPU-native release. Record the previous docs-only PR CI 53210502621 (Ubuntu/Windows success, macOS cancelled, overall failure); do not claim all green or retry the old SHA merely to repaint history.

---

## Historical original phase checklist (retained; not a fresh execution queue)


The authoritative living checklist is GitHub issue #1. This file keeps the repository-level phase structure.

## Phase 0 — Foundation

- [ ] Initialize `main`
- [ ] Pin Rust toolchain
- [ ] Create Cargo workspace
- [ ] Add fmt/clippy/test/build quality gates
- [ ] Add Linux/Windows/macOS CI baseline
- [ ] Define test conventions
- [ ] Define branch/PR conventions
- [ ] Add architecture, performance and benchmarking docs
- [ ] Create benchmark harness skeleton
- [ ] Create language front-end skeleton

Exit: clean checkout builds, CI is green, core documentation and skeletons exist.

## Phase 1 — Ergonomic language front-end

- [ ] Language sketch v0
- [ ] Grammar v0
- [ ] Lexer
- [ ] Parser
- [ ] AST
- [ ] Source spans
- [ ] Diagnostics/error recovery
- [ ] Semantic lowering
- [ ] Rust code generation
- [ ] Source mapping
- [ ] Formatter foundation
- [ ] Differential correctness tests
- [ ] Parser fuzzing
- [ ] At least 10 representative programs

Exit: representative Evolution programs lower to Rust, compile natively, match reference correctness, and satisfy runtime parity-or-better for accepted core features.

## Phase 2 — Correctness and performance infrastructure

- [ ] Reference Rust benchmark suite
- [ ] Evolution benchmark suite
- [ ] Shared inputs and expected outputs
- [ ] Automated stdout/stderr/exit-code comparison
- [ ] Warm-up and repeated samples
- [ ] Median/p95/p99 where meaningful
- [ ] CPU/memory/allocation metrics
- [ ] Generated Rust/MIR/LLVM/assembly inspection path
- [ ] Automatic ratio calculation
- [ ] PASS/FAIL/INCONCLUSIVE verdict
- [ ] CI artifacts and Markdown reports

Exit: every performance claim can be reproduced through one harness.

## Phase 3 — Core developer experience

- [ ] Script mode
- [ ] Single-file execution
- [ ] REPL feasibility
- [ ] Hot-reload feasibility
- [ ] Better parser/type/trait/generic diagnostics
- [ ] Borrow/lifetime diagnostics and inference research
- [ ] Ownership ergonomics
- [ ] Cold/warm/incremental build benchmarks
- [ ] Dependency/proc-macro/link-time analysis
- [ ] Binary-size and compile-memory analysis

## Phase 4 — Async, tooling, debug, FFI, platform

- [ ] Async syntax and diagnostics
- [ ] Pin/Unpin user-surface reduction research
- [ ] Send/Sync diagnostics
- [ ] Structured concurrency/cancellation research
- [ ] LSP completion/navigation/refactoring
- [ ] Debugger source mapping
- [ ] Profiling/coverage/sanitizer integration
- [ ] C/C++/Python/Java/Kotlin/Swift/JS/.NET interoperability
- [ ] FFI overhead benchmarks
- [ ] Cross-compilation UX

## Phase 5 — Application ecosystem

- [ ] GUI/Desktop
- [ ] Web/WASM
- [ ] Mobile
- [ ] Automation/scripting ecosystem
- [ ] Enterprise/serverless/vendor SDK gaps

Each domain must be decomposed into atomic measurable problems rather than one vague mega-task.

## Phase 6 — Specialized domains

- [ ] Machine learning/data science
- [ ] GPU/GPGPU/CUDA
- [ ] Scientific computing
- [ ] Game development
- [ ] Embedded/no_std/vendor SDK edge cases

## Phase 7 — Adoption and migration

- [ ] C/C++ migration and interoperability
- [ ] Learning/onboarding path
- [ ] Compatibility/versioning policy
- [ ] Package ecosystem strategy
- [ ] Security/advisory process
- [ ] Stable language specification path

## Immediate execution queue

1. [ ] Complete repository bootstrap (#3)
2. [ ] Put performance contract (#4) into executable benchmark infrastructure
3. [ ] Implement benchmark harness skeleton (#5)
4. [ ] Create first reference Rust benchmark
5. [ ] Create first differential correctness runner
6. [ ] Create lexer/front-end crates (#2)
7. [ ] Write language sketch and grammar v0
8. [ ] Implement lexer
9. [ ] Implement parser and AST
10. [ ] Implement Rust code generation
11. [ ] Compile first Evolution program to native code
12. [ ] Compare correctness against reference Rust
13. [ ] Compare runtime against reference Rust
14. [ ] Require `performance_ratio <= 1.00`
15. [ ] Publish benchmark result as CI artifact/report
16. [ ] Select next highest-value weakness from #6 and repeat the evidence cycle

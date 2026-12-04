# SÜTLAÇ 🍚

**SUTLAC — Stop Using Terrible Languages And Compilers.**

> **One Core. Many Forms.**
>
> Less debugging. More dessert.
>
> Born in Türkiye. Baked for the world.

Formerly Rust Evolution. Named after Turkish rice pudding. The name is a joke; the engineering is not.

**A new, independent native programming language and universal software engineering platform (in design).** One shared semantic core, less ceremony, explicit costs, and a long-term vision of multilingual development, migration and interoperability.

[Independent compiler](#independent-compiler-architecture) · [Planned CLI](#commands) · [Legacy prototype](docs/SUTLAC_LEGACY_PROTOTYPE.md) · [The actual roadmap](#where-sütlaç-is-going) · [The kitchen](#the-kitchen-planned-ecosystem)

> **Status:** independent language and compiler design. Fırın will be a standalone compiler with SÜTLAÇ-owned semantics and native code generation, not a permanent Rust transpiler. The earlier Rust Evolution v0 prototype is preserved. A bounded independent Fırın native experiment is working on Linux x86-64 in [draft PR #163](https://github.com/Naveax/Sutlac/pull/163); the full compiler and new toolchain are not yet implemented or released.

## What does SUTLAC stand for?

Nobody agreed on one expansion, so we compiled several. Choose whichever matches your current level of compiler-induced suffering.

### English (en)

| SUTLAC | Recommended use |
| --- | --- |
| **S**top **U**sing **T**errible **L**anguages **A**nd **C**ompilers. | The unofficial official expansion. |
| **S**till **U**sing **T**abs? **L**inters **A**re **C**rying. | For the whitespace wars. |
| **S**top **U**sing **T**hat **L**ibrary. **A**dd **C**innamon. | Dependency management, allegedly. |
| **S**eriously, **U**se **T**ests. **L**ogs **A**re **C**rying. | Every Friday deployment. |
| **S**ix **U**pdates, **T**welve **L**ogs, **A**nother **C**rash. | The enterprise edition. |
| **S**ource **U**nchanged, **T**ests **L**aunched, **A**nother **C**rash. | When CI has a personality. |
| **S**till **U**sing **T**hose **L**anguages? **A**bsolutely **C**ringe. | Extremely unofficial marketing. |
| **S**imply **U**ninstall **T**hose **L**anguages **A**nd **C**hill. | Do not actually do this. We need the other toolchains. |
| **S**omehow **U**sing **T**wenty **L**ibraries **A**dded **C**omplexity. | Hello, dependency graphs. |
| **S**tack **U**nderflow, **T**ears, **L**ogs, **A**nxiety, **C**innamon. | The debugging lifecycle. |
| **S**uddenly **U**pdated **T**oolchain, **L**ost **A**ll **C**onfidence. | A perfectly ordinary Monday. |
| **S**hip **U**ntested **T**hings? **L**egal **A**dvises **C**aution. | Absolutely not our release policy. |
| **S**enior **U**ses **T**erminal, **L**aptop **A**chieves **C**ombustion. | Thermal throttling is not a backend. |
| **S**oftware **U**nder **T**est, **L**unch **A**gain **C**ancelled. | CI eats first. |

### Türkçe (tr)

| SÜTLAÇ | Kullanım alanı |
| --- | --- |
| **S**abah **Ü**çte **T**estler, **L**ütfen **A**rtık **Ç**alışın. | Gece mesaisi. |
| **S**ıkıldık **Ü**ç **T**ane **L**anet **A**racı **Ç**alıştırmaktan. | Araç zinciri tasarımı. |
| **S**en **Ü**şen, **T**üm **L**ogları **A**raçlar **Ç**özsün. | Geliştirici deneyimi. |
| **S**akın **Ü**zülme; **T**üm **L**anetler **A**ncak **Ç**alışınca biter. | Derleyiciyle barış görüşmeleri. |
| **S**ürekli **Ü**retilen **T**uhaf **L**isanlara **A**rtık **Ç**özüm. | Vizyon belgesinin tatlı hali. |
| **S**istemi **Ü**ç **T**estle **L**ansmana **A**lma, **Ç**öker. | Prod cuma günü de prod. |
| **S**abah **Ü**retimde **T**elaş, **L**oglarda **A**ğlama **Ç**ığlıkları. | Nöbetçi mühendis sürümü. |
| **S**ürüm **Ü**stüne **T**arçın, **L**oglara **A**yran **Ç**alkala. | Kesinlikle teknik tavsiye değildir. |
| **S**en **Ü**zülme, **T**arçın **L**azım; **A**l **Ç**ayını. | Derleme devam ederken. |

### International dessert diplomacy

The following are playful localized backronyms, not a list of implemented compiler locales. Latin-script variants keep S-U-T-L-A-C (accented equivalents where appropriate).

| Language | Local expansion | Rough English meaning |
| --- | --- | --- |
| Deutsch (de) | **S**echs **U**pdates, **T**ausend **L**ogs, **A**lles **C**haos. | Six updates, a thousand logs, everything is chaos. |
| Français (fr) | **S**ix **U**sines, **T**rois **L**angages, **A**ucun **C**afé. | Six factories, three languages, no coffee. |
| Español (es) | **S**eis **U**suarios, **T**res **L**enguajes, **A**bsoluto **C**aos. | Six users, three languages, absolute chaos. |
| Italiano (it) | **S**e **U**si **T**ecnologie **L**ente, **A**mico, **C**ambia. | If you use slow technology, friend, change. |
| Português (pt) | **S**empre **U**sando **T**ecnologia **L**enta? **A**migo, **C**hega. | Always using slow technology? Friend, enough. |
| Nederlands (nl) | **S**teeds **U**pdates, **T**alloze **L**ogs, **A**ltijd **C**haos. | Constant updates, countless logs, always chaos. |

For non-Latin writing systems, the joke is localized rather than forcing six unnatural Latin initials:

| Language | Local slogan |
| --- | --- |
| 日本語 (ja) | コンパイルできない？シナモンが足りない。 |
| 中文 (zh) | 编译失败？一定是肉桂放少了。 |
| 한국어 (ko) | 컴파일 실패? 계피가 부족한가 봐요. |
| العربية (ar) | فشلت عملية الترجمة البرمجية؟ ربما نسيت القرفة. |
| Русский (ru) | Не компилируется? Значит, мало корицы. |

Translation: Compilation failed? Probably not enough cinnamon.

## The kitchen (planned ecosystem)

| Ingredient / utensil | Engineering role | Kitchen translation |
| --- | --- | --- |
| Fırın (Oven) | Compiler | Bakes source into binaries. |
| Kaşık (Spoon) | Package manager | Scoops up dependencies. |
| Kazan (Cauldron) | Migration engine | Puts your legacy code in the pot. |
| Tarçın (Cinnamon) | Optimizer | Adds flavor, not hidden allocations. |
| Süt (Milk) | Optional runtime | Optional milk; mandatory correctness. |
| Pirinç (Rice) | Standard library | The grains of the ecosystem. |
| Kepçe (Ladle) | Debugger | Scoops bugs out of the pot. |
| Usta (Master chef) | AI engineering | Writes recipes; tests still decide. |
| Terazi (Scale) | Benchmarks and cost analysis | Measures performance, not vibes. |
| Elek (Sieve) | Verification | Filters out questionable ingredients. |
| Hamur (Dough) | Multi-syntax frontend | Different shapes, same semantics. |
| Köprü (Bridge) | Interoperability | Connects kitchens without rewriting dinner. |
| Tepsi (Tray) | Build and deployment | Carries the finished binaries. |
| Ocak (Stove) | GPU computing | For workloads that need more heat. |
| Tarif (Recipe) | Language specification | Read before adding random ingredients. |
| Mutfak (Kitchen) | Developer studio | Where the mess happens. |

These are proposed component identities from the [design archive](docs/SUTLAC_CONVERSATION_ARCHIVE_2026-12-03.md), not an inventory of shipped tools.

## The totally unofficial programming language roast

All jokes below are fictional stereotypes, not benchmark results. The project actively learns from these languages.

| Language | Kitchen review |
| --- | --- |
| C | Here's a knife. The manual says be careful. |
| C++ | Here's a kitchen, a knife, and 40 years of compatible knife handles. |
| Rust | The borrow checker wants to know who owns the spoon. Fair question. |
| Python | Beautiful recipe. Dinner is waiting for the native extension. |
| JavaScript | The oven was a number yesterday. Today it is a string. |
| TypeScript | The oven has a type. At runtime, someone still has to turn it on. |
| Java | Please instantiate AbstractRicePuddingFactoryProvider. |
| Go | If err != nil, return the pudding. |
| Zig | You choose the allocator. You also do the dishes. |
| SÜTLAÇ | Building its own oven. The old one stays in the museum (and the test lab). |

### Kitchen engineering standards (satire)

- **RFC** — Recipe For Cinnamon. Actual language RFCs still need semantic review.
- **LTS** — Long-Term Sütlaç. A support policy, not a shelf-life claim.
- **CI/CD** — Continuous Ingredients / Continuous Dessert. Actual CI must pass.
- **RAM** — Rice Allocation Management. Real allocation costs remain explicit.
- **GPU** — Grains Processing Unit. Actual GPU support is future work.
- **FFI** — Foreign Food Interface. Actual foreign calls retain their ABI and safety boundaries.
- **404** — Dessert not found. Check whether the test runner ate it.

### Totally fictional release notes from the future

```text
v99.0.0-pudding.1
+ Added: a second spoon for parallel workloads.
+ Fixed: one developer thought cinnamon was a thread sanitizer.
+ Fixed: the oven now refuses to bake undefined behavior.
- Removed: the assumption that "works on my machine" is a proof.
! Known issue: the README compiles faster than the compiler.
```

No such release exists. Please do not file a bug about the missing spoon.

## Frequently unasked questions

**Is Sütlaç faster than Rust?**  
Rice pudding has not passed the benchmark harness. Equivalent correctness first, controlled native performance second, dessert third.

**Is the compiler memory-safe?**  
That's an engineering acceptance criterion, not something cinnamon can certify.

**Can I replace Python with Sütlaç?**  
Not today. Kazan is a migration vision, not a magic cauldron.

**Why is my build failing?**  
Check the actual diagnostic before adding more cinnamon.

**Does the runtime require milk?**  
No mandatory VM, no mandatory GC, no mandatory dairy.

**Is it production-ready?**  
The dessert is. The experimental language is not.

**What is the release process?**  
Preheat Fırın, check the tests, bake the binary, measure with Terazi. Never serve a failing build.

**Can I use Sütlaç without cinnamon?**  
Yes. Optimizations should be opt-in where appropriate, not mandatory seasoning.

**Is this a replacement for every programming language?**  
Not today, and never by marketing decree. We need working semantics, interoperability and evidence before claiming anything.

**Can I open a pull request with an actual rice pudding recipe?**  
Save it for dinner. The compiler needs tests more than it needs milk.

### Imaginary compiler output (satire, not actual commands or diagnostics)

```text
$ sutlac bake main.stc --extra-cinnamon
[FIRIN] Preheating compiler...
[KASIK] Dependency spoon ready.
[TARCIN] Optimizing the flavor.
[ELEK] Error: test failed. Dessert withheld.
[USTA] Suggestion: fix the bug, not the benchmark.
```

> **May your builds be reproducible, your memory safe, and your Sütlaç warm.**

---

## The serious part

SÜTLAÇ (ASCII: SUTLAC) is a new standalone language design, with its own specification, compiler, intermediate representations and native compilation path. The previous Rust Evolution prototype provides historical evidence and a reference corpus; the new compiler is not merely a rebrand or a permanent Rust source generator. The goal is Rust-class safety and native performance with lower ceremony, verifiable semantics and explicit costs.

The project targets a universal software engineering platform: one semantic core, multiple source presentations, incremental project migration, cross-ecosystem interoperability and AI-assisted tooling. These are design goals. The legacy v0 specification and tests remain authoritative for the old prototype only.

## North star

> **Simple things simple. Complex things possible. Hidden costs forbidden.**

Long term, the project aims to scale from scripting and applications down to systems, embedded/kernel/driver work and across to GPU/graphics, data/AI/scientific, distributed and verified domains through a small shared core plus capabilities/profiles, libraries, optional runtimes, backends and tooling.

See [Omni Vision](docs/OMNI_VISION.md) and the [SÜTLAÇ design archive](docs/SUTLAC_CONVERSATION_ARCHIVE_2026-12-03.md) for the long-term architecture.

## Independent compiler research status

[PR #163](https://github.com/Naveax/Sutlac/pull/163) is the native Fırın lane, with typed stack IR, u64 arithmetic, bounded locals, loops, branches and direct ELF64 output. Its exploratory [hosted benchmark](https://github.com/Naveax/Sutlac/actions/runs/47128456375) passed exact-output checks against C, Rust, Zig and C#. Neither two workloads nor legacy Rust CI establish production readiness. [PR #164](https://github.com/Naveax/Sutlac/pull/164) and [PR #165](https://github.com/Naveax/Sutlac/pull/165) are separate legacy evo/Rust-codegen research; their timings are not Fırın timings.

## Where SÜTLAÇ is going

| Direction | Status / next milestone |
| --- | --- |
| Fırın / native compiler | New independent compiler, own typed IR and native backend; host and backend selection pending research. |
| Tarçın / performance | Existing differential benchmark contract; dedicated optimizer and additional backends are future work. |
| Hamur / syntax families | Research: shared semantics across Sütlaç and familiar programming syntax styles, not automatic full compatibility. |
| Human-language support | [Design proposal (PR #161)](https://github.com/Naveax/Sutlac/pull/161): English compatibility, Turkish opt-in first, then audited language packs. |
| Kazan / migration | Planned read-only project inventory, explicit conversion, dependency graph and independent behavior validation. |
| Kaşık + Köprü / packages and interop | Planned versioned manifests, locks, ABI/runtime boundaries and adapters. |
| Usta + Terazi / AI engineering | Planned structured diagnostics, verified edits and successful-task token/cost benchmarks. |
| Pirinç, Süt, Kepçe, Mutfak | Planned standard library, optional runtime, debugger and developer studio. |
| Ocak / domain backends | Future GPU, WASM and other target-specific work after semantic and safety gates. |

The proposed `.stc` extension, `sutlac.toml`, `sutlac.lock` and `sutlac` CLI are future naming/compatibility work. Existing `.evo` files and `evo-*` crates remain the actual working interfaces.

## Independent compiler architecture

Illustrative target architecture (not implemented):

```mermaid
flowchart TD
  A[Sutlac syntax and localized keyword packs] --> B[Hamur / frontend]
  K[Future syntax adaptations] --> B
  B --> C[Firin / AST HIR and semantic analysis]
  C --> M[Verified typed MIR]
  M --> D[Tarcin / explicit optimization]
  D --> E[Native codegen / object files / linker]
  E --> N[Native executable or library]
  D --> F[Future WASM and GPU backends]
  G[Kazan migration] --> B
  H[Kasik packages / Kopru interop] --> C
  I[Usta AI suggestions] --> B
  C --> J[Elek verification / Terazi evidence]
```

Fırın's native path will not emit Rust source or require rustc/Cargo. Using an existing compiler backend or a host language for bootstrapping is compatible with independent semantics; the exact choices remain open. See [the independent compiler design and acceptance gates](docs/SUTLAC_INDEPENDENT_COMPILER.md).

### Human languages, not just programming languages

English and Turkish are the initial proposed keyword locales. Further locales require versioned mappings, Unicode safety tests, deterministic parsing and source-span preservation. Display localization and source syntax are separate settings. Identifiers, strings and ABI names must not be silently translated.

Illustrative Turkish source (not supported today):

```text
fonksiyon add(a tamsayi, b tamsayi) tamsayi
    döndür a + b
son

yaz add(10, 20)
```

The current English grammar can express the equivalent calculation using `fn`, `int`, `return`, `end` and `print`. The localization goal is equivalent semantics, not a separate compiler per country.

## Legacy prototype compiler path

The preserved Rust Evolution experiment uses this pipeline; it is not the target Fırın architecture:

```text
Legacy .evo source
  -> lexer
  -> parser
  -> semantic lowering
  -> generated Rust
  -> rustc
  -> native binary
```

There is no mandatory VM or standalone managed runtime.

## Legacy prototype implemented core

The historical v0 implementation includes, among other documented validated slices:

- integer, boolean and current literal/static string values;
- bindings with first-definition vs reassignment analysis;
- inferred mutability;
- arithmetic and comparisons;
- strict short-circuit `and` / `or` / `not` with no truthiness;
- `input_int`;
- `repeat ... end`;
- `if / else / end`;
- compact typed named functions with direct static calls, forward calls and recursion;
- lexical block locals;
- nominal Records v0 and Enums v0 with explicit by-value ownership;
- bounded immutable references and explicit one-thread shared owners;
- append-only sequences with checked lookup, and generational arenas with checked handles, as documented in the v0 spec;
- source-native diagnostics, bounded recovery, move-origin notes and conservative spelling help;
- formatter support;
- generated-Rust source mapping;
- rustc diagnostic remapping to Evolution source;
- native `check`, `emit-rust`, `build`, `run`, and `fmt` workflows;
- verified persistent native compile caching for unchanged `evo run` inputs, with an explicit `--no-cache` bypass;
- verified local native artifact reuse for unchanged `evo build` inputs, also with explicit `--no-cache` bypass;
- differential correctness/performance harness with raw/JSON/Markdown artifacts, LLVM comparison, binary-size comparison and exact executable parity evidence.

The authoritative **legacy** implemented language semantics are in `docs/LANGUAGE_SPEC_V0.md`. A new standalone specification (Tarif) is required before claiming support in Fırın. Build/run cache behavior is tooling, not language semantics; see `docs/FAST_EDIT_RUN_CACHE.md` and `docs/BUILD_CACHE.md`.

## Legacy prototype example (runnable with evo)

```text
fn step(x int) int
    if x > 1 and not (x == 7)
        return x / 2
    else
        return x + 3
    end
end

n = input_int
x = input_int
sum = 0
repeat n
    x = step(x)
    sum = sum + x
end
print sum
```

## Commands

### Standalone SÜTLAÇ toolchain (planned)

The intended user workflow uses SÜTLAÇ itself, not Cargo or rustc. The following examples are **proposed syntax, not runnable today**. There is no independent compiler release yet.

```text
sutlac new hello
cd hello
sutlac check
sutlac build --release
sutlac run
sutlac test
sutlac fmt --check
```

### Fırın — the standalone compiler (planned)

```text
firin check src/main.stc
firin build src/main.stc -o hello
firin emit-ir src/main.stc
firin emit-obj src/main.stc -o hello.o
```

Fırın owns the compiler pipeline. SÜTLAÇ owns the language; a host implementation language does not define its semantics. The packaged native compiler must not require generating Rust or invoking rustc/Cargo.

### Kitchen toolchain commands (planned)

| Command | Planned component | Purpose |
| --- | --- | --- |
| `sutlac new demo` | Tepsi | New project |
| `sutlac check` | Fırın | Semantic validation |
| `sutlac build --release` | Fırın / Tepsi | Native artifact |
| `sutlac run` | Fırın / Tepsi | Build and run |
| `sutlac fmt` | Hamur / Fırın | Format |
| `sutlac add <package>` | Kaşık | Dependency management |
| `sutlac migrate ./legacy --analyze-only` | Kazan | Read-only migration analysis |
| `sutlac optimize` | Tarçın | Explicit optimization |
| `sutlac debug` | Kepçe | Debugging |
| `sutlac test` / `sutlac verify` | Elek | Testing and verification |
| `sutlac cost` | Terazi | Performance and cost reports |
| `sutlac ai` | Usta | Verified AI-assisted development |
| `sutlac deploy` | Tepsi | Explicit deployment |
| `sutlac studio` | Mutfak | Developer studio |

Proposed locale commands (display locale is independent of source syntax):

```text
sutlac check --lang tr
sutlac check --lang en
sutlac locale list
sutlac fmt src/main.stc --to-locale tr --output preview.stc
```

Proposed project structure:

```text
hello/
├── sutlac.toml
├── sutlac.lock
├── src/main.stc
└── tests/
```

Exact CLI arguments, binary names, artifact formats and permissions are design candidates. See [independent compiler direction](docs/SUTLAC_INDEPENDENT_COMPILER.md).

### Commands that exist exclusively in the README (satire)

```text
sutlac bake --extra-cinnamon
sutlac debug --find-my-spoon
sutlac optimize --make-it-delicious
sutlac test --please-pass-this-time
sutlac deploy --friday --absolutely-not
```

### Try the preserved legacy prototype today

The old `evo` compiler is still available for experiments, tests and comparison. Its actual installation, Cargo commands, platform-specific executable paths, benchmark commands and historical cache evidence are preserved in the [legacy prototype guide](docs/SUTLAC_LEGACY_PROTOTYPE.md). Do not confuse it with the new independent compiler.

## Non-negotiable zero-cost runtime rule

For equivalent semantics, inputs, target, toolchain and optimization conditions:

```text
T_evolution <= T_reference_rust
performance_ratio = T_evolution / T_reference_rust <= 1.00
```

Correctness must match first. Stable regressions are not accepted because syntax is shorter.

If independently compiled executables are byte-identical after correctness PASS, runtime parity is deterministic; raw wall-clock timing remains reported but scheduler noise cannot turn the same executable into a real regression.

See `docs/PERFORMANCE_CONTRACT.md` and `docs/BENCHMARKING.md`.

## Hidden-cost policy

Core/zero-cost ergonomics must not silently add:

- heap allocation;
- clone;
- boxing;
- dynamic dispatch;
- reference counting;
- mandatory GC/VM/runtime layers.

The long-term ZERO / EXPLICIT / MANAGED direction is documented in `docs/COST_MODEL.md`.

## Profiles and domains

The long-term platform may expose domain profiles/capabilities for systems, scripting, web, GPU, data, distributed, embedded, game, enterprise, verified and hardware-oriented work.

Profiles are intended to select capabilities, validation, libraries, backends and runtime/cost requirements, **not** to create unrelated dialects with different core semantics.

See `docs/PROFILE_MODEL.md`.

## Continue this project in a fresh chat/session

GitHub is deliberately the durable memory layer.

If a new assistant/session is asked to **“continue SÜTLAÇ”** (formerly **“continue Rust Evolution”**), it should recover project context from GitHub rather than require the entire chat history. Start with:

1. `AGENTS.md`
2. `docs/PROJECT_STATE.md`
3. `docs/NEXT_ACTION.md`
4. the active issue/PR named there
5. current GitHub Actions for that head SHA

Detailed procedure: `docs/CONTINUATION_PROTOCOL.md`.

`docs/NEXT_ACTION.md` is intentionally the single continuation pointer. If it is stale relative to GitHub, correct it during the session.

## Current active work

Volatile issue/PR/CI status is intentionally not hardcoded here beyond accepted evidence. Read `docs/PROJECT_STATE.md` and `docs/NEXT_ACTION.md`, then verify the referenced GitHub issue/PR and exact-head Actions state.

## Research model

SÜTLAÇ may study ideas from many languages and ecosystems, but syntax is not copied wholesale. Each serious idea should be evaluated through the research matrix in `research/languages/README.md` and classified as Core, Profile/Capability, Library, Optional Runtime, Backend or Tooling.

## Engineering principles

- `main` remains stable.
- Focused feature/research/experiment/benchmark branches are used for real work.
- Correctness comes before benchmark claims.
- Safety is not traded for speed.
- Ergonomics cannot hide runtime cost.
- Failed experiments and regressions are recorded rather than erased.
- User-facing spec updates happen only after behavior is proven.
- Duplicate CI runs for the same logical SHA/workflow/input are forbidden.
- Every significant merge or incomplete stopping point updates the durable handoff files.

## Key project documents

- `AGENTS.md` — mandatory agent/continuation/CI contract
- `docs/PROJECT_STATE.md` — verified current status
- `docs/NEXT_ACTION.md` — exact continuation point
- [Independent compiler direction](docs/SUTLAC_INDEPENDENT_COMPILER.md) — new language/compiler target and acceptance gates
- [Legacy prototype commands](docs/SUTLAC_LEGACY_PROTOTYPE.md) — existing executable and historical evidence
- `docs/LANGUAGE_SPEC_V0.md` — implemented legacy language
- `docs/FAST_EDIT_RUN_CACHE.md` — verified `evo run` cache behavior and turnaround evidence
- `docs/BUILD_CACHE.md` — verified unchanged-`evo build` artifact cache contract/evidence
- [SÜTLAÇ conversation and design archive](docs/SUTLAC_CONVERSATION_ARCHIVE_2026-12-03.md) — current branding and long-term design proposals
- [Multilingual design proposal (PR #161)](https://github.com/Naveax/Sutlac/pull/161) — proposed source locales, Unicode policy and localization gates
- `docs/OMNI_VISION.md` — long-term north star
- `docs/DECISIONS.md` — durable architecture/language decisions
- `docs/COST_MODEL.md` — explicit cost architecture
- `docs/PROFILE_MODEL.md` — profile/capability architecture
- `docs/PERFORMANCE_CONTRACT.md` — runtime invariant
- `docs/BENCHMARKING.md` — differential and turnaround evidence policy
- `docs/ROADMAP.md` + issue #1 — staged roadmap
- `research/languages/README.md` — multi-language idea evaluation matrix

## Project tracking

Core long-lived issues include:

- #1 Master roadmap
- #2 Ergonomic language/frontend program
- #4 Runtime performance invariant
- #5 Benchmark/differential system
- #6 Rust weakness map

Atomic P0 issues/PRs are created as the implementation progresses.

# SÜTLAÇ 🍚

**SUTLAC — Stop Using Terrible Languages And Compilers.**

> **One Core. Many Forms.**
>
> Less debugging. More dessert.
>
> Born in Türkiye. Baked for the world.

Formerly Rust Evolution. Named after Turkish rice pudding. The name is a joke; the engineering is not.

**An experimental native programming language and universal software engineering platform.** One shared semantic core, less ceremony, explicit costs, and a long-term vision of multilingual development, migration and interoperability.

[What works today](#current-implemented-core) · [Try the current compiler](#commands) · [Future CLI](#6-the-future-kitchen-cli-proposal-only-not-executable-today) · [The actual roadmap](#where-sütlaç-is-going) · [The kitchen](#the-kitchen-planned-ecosystem)

> **Status:** experimental. The existing Rust-backed compiler works within its documented v0 subset. SÜTLAÇ is the new project identity; the new CLI, extension, international keyword packs and kitchen-branded tools are proposals, not shipped features.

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
| SÜTLAÇ | Currently a small Rust-backed kitchen with a suspiciously ambitious menu. |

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

SÜTLAÇ (ASCII: SUTLAC) is the independent project identity of the experimental language previously known as Rust Evolution. The engineering foundation is the existing Rust-backed compiler, not a rewrite. The goal is Rust-class safety and native performance with lower ceremony, verifiable semantics and explicit costs.

The project is evolving toward a universal software engineering platform: one semantic core, multiple source presentations, incremental project migration, cross-ecosystem interoperability and AI-assisted tooling. These are research directions; the existing v0 implementation and tests are the authority for current behavior.

## North star

> **Simple things simple. Complex things possible. Hidden costs forbidden.**

Long term, the project aims to scale from scripting and applications down to systems, embedded/kernel/driver work and across to GPU/graphics, data/AI/scientific, distributed and verified domains through a small shared core plus capabilities/profiles, libraries, optional runtimes, backends and tooling.

See [Omni Vision](docs/OMNI_VISION.md) and the [SÜTLAÇ design archive](docs/SUTLAC_CONVERSATION_ARCHIVE_2026-12-03.md) for the long-term architecture.

## Where SÜTLAÇ is going

| Direction | Status / next milestone |
| --- | --- |
| Fırın / native compiler | Existing Rust codegen foundation; evolve toward a typed shared IR only with evidence. |
| Tarçın / performance | Existing differential benchmark contract; dedicated optimizer and additional backends are future work. |
| Hamur / syntax families | Research: shared semantics across Sütlaç and familiar programming syntax styles, not automatic full compatibility. |
| Human-language support | [Design proposal (PR #161)](https://github.com/Naveax/Sutlac/pull/161): English compatibility, Turkish opt-in first, then audited language packs. |
| Kazan / migration | Planned read-only project inventory, explicit conversion, dependency graph and independent behavior validation. |
| Kaşık + Köprü / packages and interop | Planned versioned manifests, locks, ABI/runtime boundaries and adapters. |
| Usta + Terazi / AI engineering | Planned structured diagnostics, verified edits and successful-task token/cost benchmarks. |
| Pirinç, Süt, Kepçe, Mutfak | Planned standard library, optional runtime, debugger and developer studio. |
| Ocak / domain backends | Future GPU, WASM and other target-specific work after semantic and safety gates. |

The proposed `.stc` extension, `sutlac.toml`, `sutlac.lock` and `sutlac` CLI are future naming/compatibility work. Existing `.evo` files and `evo-*` crates remain the actual working interfaces.

### One semantic core, many forms

Illustrative future architecture:

```mermaid
flowchart TD
  A[Sutlac syntax and localized keyword packs] --> B[Hamur / frontend]
  K[Future syntax adaptations] --> B
  B --> C[Firin / shared typed semantics]
  C --> D[Tarcin / explicit optimization]
  D --> E[Rust backend]
  D --> F[Future WASM / native / GPU backends]
  G[Kazan migration] --> B
  H[Kasik packages / Kopru interop] --> C
  I[Usta AI suggestions] --> B
  C --> J[Elek verification / Terazi evidence]
```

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

## Current compiler path

Today the proven pipeline remains:

```text
SÜTLAÇ / legacy .evo source
  -> lexer
  -> parser
  -> semantic lowering
  -> generated Rust
  -> rustc
  -> native binary
```

There is no mandatory VM or standalone managed runtime.

## Current implemented core

The current accepted language includes, among other validated slices:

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

The authoritative implemented language semantics are in `docs/LANGUAGE_SPEC_V0.md`. Build/run cache behavior is tooling, not language semantics; see `docs/FAST_EDIT_RUN_CACHE.md` and `docs/BUILD_CACHE.md`.

## Example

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

### 1. Get the current compiler running

The kitchen has a new name, but the oven is still the existing Rust-backed `evo` executable. All commands in sections 1–5 use the current implementation. Run them from the repository root. Install Rust via rustup first; the repository pins Rust **1.98.0** with rustfmt and Clippy.

```bash
git clone https://github.com/Naveax/Sutlac.git
cd Sutlac
rustup show
cargo build -p evo-cli
cargo run -p evo-cli -- run examples/basic.evo
```

The first Cargo build resolves dependencies and creates a local lockfile if one is absent. The following developer commands using `--locked` assume that local lockfile already exists; on a clean checkout, run the build above first.

Expected program output: `2`. One plus one. The oven has passed its first culinary exam.

### 2. Everyday cooking (current CLI)

| Task | Command |
| --- | --- |
| Validate source | `cargo run -p evo-cli -- check examples/basic.evo` |
| Execute | `cargo run -p evo-cli -- run examples/basic.evo` |
| Inspect generated Rust | `cargo run -p evo-cli -- emit-rust examples/basic.evo` |
| Check formatting without changes | `cargo run -p evo-cli -- fmt examples/basic.evo --check` |
| Format in place | `cargo run -p evo-cli -- fmt examples/basic.evo` |
| Build native executable | `cargo run -p evo-cli -- build examples/basic.evo` |
| Run without native cache | `cargo run -p evo-cli -- run examples/basic.evo --no-cache` |
| Build without native cache | `cargo run -p evo-cli -- build examples/basic.evo --no-cache` |

The formatter modifies the selected file unless `--check` is used. The check command validates the frontend and Rust generation; it does not replace a native build or runtime tests. `emit-rust` prints to stdout.

### 3. Bake a binary (Windows / Linux / macOS)

Use an explicit output path to keep build artifacts out of the examples directory.

**Windows PowerShell:**

```powershell
cargo run -p evo-cli -- build examples/basic.evo target/basic.exe
.\target\basic.exe
```

**Linux / macOS:**

```bash
cargo run -p evo-cli -- build examples/basic.evo target/basic
./target/basic
```

Add `--no-cache` after the output path for a cold native compilation. Without an explicit output path, the current CLI builds next to the source (`examples/basic.exe` on Windows, `examples/basic` on Unix-like systems).

To invoke the already-built compiler directly after section 1:

```powershell
.\target\debug\evo.exe check examples/basic.evo
```

```bash
./target/debug/evo check examples/basic.evo
```

### 4. Developer quality gates (current Cargo workspace)

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
cargo build --workspace --release --locked
```

These validate the compiler workspace, not an arbitrary future Sütlaç application. Do not use a passing README or a fresh cinnamon delivery as proof of compiler correctness.

### 5. Measure, don't market (current benchmark harness)

```bash
cargo run -p evo-bench -- run benchmarks/cases/arithmetic-smoke --report-only
cargo run -p evo-bench -- run benchmarks/cases/generational-arena-v0
```

Optional report directory: `--out target/my-benchmark-report`. The strict mode reports PASS / FAIL / INCONCLUSIVE; `--report-only` is for collecting evidence, not a passing performance gate. See [Benchmarking](docs/BENCHMARKING.md). Use a controlled host for performance conclusions.

### 6. The future kitchen CLI (proposal only, not executable today)

The proposed unified ASCII entry point is `sutlac`. These are **design examples**, not supported commands, installers or release promises. The current `evo` executable, `.evo` files and Cargo crate names remain unchanged.

| Future command | Planned tool | Intent |
| --- | --- | --- |
| `sutlac new demo` | Tepsi | Create a project. |
| `sutlac check main.stc` | Fırın | Validate source. |
| `sutlac run main.stc` | Fırın / Tepsi | Build and execute. |
| `sutlac build main.stc` | Fırın / Tepsi | Generate a native artifact. |
| `sutlac fmt main.stc` | Fırın / Hamur | Format source. |
| `sutlac add <package>` | Kaşık | Resolve dependencies with explicit install consent. |
| `sutlac migrate ./legacy --analyze-only` | Kazan | Inspect a project without modifying it. |
| `sutlac optimize` | Tarçın | Inspect/apply explicitly selected optimizations. |
| `sutlac debug main.stc` | Kepçe | Debug source-level execution. |
| `sutlac test` | Elek | Run project tests. |
| `sutlac verify` | Elek | Validate declared contracts. |
| `sutlac cost` | Terazi | Report measurable costs. |
| `sutlac ai` | Usta | Opt-in AI assistance, with independent validation. |
| `sutlac deploy` | Tepsi | Explicit deployment. |
| `sutlac studio` | Mutfak | Developer studio. |

The intended command vocabulary uses English verbs for international compatibility. Turkish tool names remain the component identities; direct tool executables/aliases are not yet specified.

**Proposed multilingual CLI:**

```text
sutlac check main.stc --lang tr
sutlac check main.stc --lang en
sutlac locale list
sutlac fmt main.stc --to-locale tr --output preview.stc
```

In this proposed interface `--lang` changes display language, not source semantics. Source conversion is explicit, and the preview must not overwrite the original. See [multilingual proposal #161](https://github.com/Naveax/Sutlac/pull/161). The exact syntax and permission model require implementation and conformance tests.

**Proposed project recipe:**

```text
demo/
├── sutlac.toml
├── sutlac.lock
├── src/main.stc
└── tests/
```

### 7. Commands that exist exclusively in the README (satire)

```text
sutlac bake --extra-cinnamon
sutlac debug --find-my-spoon
sutlac optimize --make-it-delicious
sutlac test --please-pass-this-time
sutlac deploy --friday --absolutely-not
```

These are jokes. If they work, please verify which executable you actually installed.

### Fast edit-run cache

`evo run` validates the current source and generated Rust on every invocation, then reuses a verified native artifact when all compilation-relevant identity data still matches. A warm cache hit does not invoke rustc compilation.

The cache uses deterministic per-user storage or the `EVO_CACHE_DIR` override. Exact identity files are verified in addition to the cache index; corrupt or incomplete entries fail closed to recompilation. `--no-cache` forces a cold compile path.

See `docs/FAST_EDIT_RUN_CACHE.md` for locations, invalidation inputs, limits, safety boundaries, and the controlled Ubuntu turnaround evidence.

### Verified build artifact cache

`evo build` also keeps full frontend validation/lowering/codegen on every invocation. For an exact unchanged compilation identity, it may reuse a verified native artifact from the separate `build-cache-v0` tooling cache and copy it to the requested output path without invoking rustc compilation.

The cache verifies exact Evolution source, exact generated Rust, compiler/configuration identity, completion state and a regular non-symlink native artifact. Corrupt/unavailable cache state fails closed to normal compilation. `--no-cache` bypasses lookup and publication.

Historical accepted evidence, not a fresh measurement of the SÜTLAÇ branding revision: final PR #81 measured **17.177 ms** warm cached median on the controlled Ubuntu Enums v0 fixture versus the accepted #76 **96.986 ms** uncached warm baseline, with exact warm rustc compile count **0** and correctness **PASS**. Final PR CI #338 and post-merge main CI #339 were green on Ubuntu, Windows and macOS. Timing is supporting evidence; zero compilation plus correct output is the hard gate.

See `docs/BUILD_CACHE.md` for cache layout, identity, failure behavior, limits and retained evidence.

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
- `docs/LANGUAGE_SPEC_V0.md` — implemented language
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

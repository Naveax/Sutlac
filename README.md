# SÜTLAÇ 🍚

**SUTLAC — Stop Using Terrible Languages And Compilers.**

> **One Core. Many Forms.**
>
> Less debugging. More dessert.
>
> Born in Türkiye. Baked for the world.

Formerly Rust Evolution. Named after Turkish rice pudding. The name is a joke; the engineering is not.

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

### Türkçe (tr)

| SÜTLAÇ | Kullanım alanı |
| --- | --- |
| **S**abah **Ü**çte **T**estler, **L**ütfen **A**rtık **Ç**alışın. | Gece mesaisi. |
| **S**ıkıldık **Ü**ç **T**ane **L**anet **A**racı **Ç**alıştırmaktan. | Araç zinciri tasarımı. |
| **S**en **Ü**şen, **T**üm **L**ogları **A**raçlar **Ç**özsün. | Geliştirici deneyimi. |
| **S**akın **Ü**zülme; **T**üm **L**anetler **A**ncak **Ç**alışınca biter. | Derleyiciyle barış görüşmeleri. |
| **S**ürekli **Ü**retilen **T**uhaf **L**isanlara **A**rtık **Ç**özüm. | Vizyon belgesinin tatlı hali. |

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

Rust Evolution is an experimental language/platform project focused on making Rust-class safety and native performance available with substantially lower ceremony, while keeping hidden costs forbidden and engineering claims measurable.

## North star

> **Simple things simple. Complex things possible. Hidden costs forbidden.**

Long term, the project aims to scale from scripting and applications down to systems, embedded/kernel/driver work and across to GPU/graphics, data/AI/scientific, distributed and verified domains through a small shared core plus capabilities/profiles, libraries, optional runtimes, backends and tooling.

See `docs/OMNI_VISION.md` for the long-term architecture. It is a vision document, not a claim that all those domains are implemented today.

## Current compiler path

Today the proven pipeline remains:

```text
Evolution source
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

From the workspace:

```text
cargo run -p evo-cli -- check examples/basic.evo
cargo run -p evo-cli -- emit-rust examples/basic.evo
cargo run -p evo-cli -- run examples/basic.evo
cargo run -p evo-cli -- run examples/basic.evo --no-cache
cargo run -p evo-cli -- build examples/basic.evo
cargo run -p evo-cli -- build examples/basic.evo --no-cache
cargo run -p evo-cli -- build examples/basic.evo target/basic --no-cache
cargo run -p evo-cli -- fmt examples/basic.evo
```

### Fast edit-run cache

`evo run` validates the current source and generated Rust on every invocation, then reuses a verified native artifact when all compilation-relevant identity data still matches. A warm cache hit does not invoke rustc compilation.

The cache uses deterministic per-user storage or the `EVO_CACHE_DIR` override. Exact identity files are verified in addition to the cache index; corrupt or incomplete entries fail closed to recompilation. `--no-cache` forces a cold compile path.

See `docs/FAST_EDIT_RUN_CACHE.md` for locations, invalidation inputs, limits, safety boundaries, and the controlled Ubuntu turnaround evidence.

### Verified build artifact cache

`evo build` also keeps full frontend validation/lowering/codegen on every invocation. For an exact unchanged compilation identity, it may reuse a verified native artifact from the separate `build-cache-v0` tooling cache and copy it to the requested output path without invoking rustc compilation.

The cache verifies exact Evolution source, exact generated Rust, compiler/configuration identity, completion state and a regular non-symlink native artifact. Corrupt/unavailable cache state fails closed to normal compilation. `--no-cache` bypasses lookup and publication.

The accepted final PR #81 evidence measured **17.177 ms** warm cached median on the controlled Ubuntu Enums v0 fixture versus the accepted #76 **96.986 ms** uncached warm baseline, with exact warm rustc compile count **0** and correctness **PASS**. Final PR CI #338 and post-merge main CI #339 were green on Ubuntu, Windows and macOS. Timing is supporting evidence; zero compilation plus correct output is the hard gate.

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

If a new assistant/session is asked to **“continue Rust Evolution”**, it should not require the entire chat history. Start with:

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

Rust Evolution may study ideas from many languages and ecosystems, but syntax is not copied wholesale. Each serious idea should be evaluated through the research matrix in `research/languages/README.md` and classified as Core, Profile/Capability, Library, Optional Runtime, Backend or Tooling.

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

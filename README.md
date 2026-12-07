# SÜTLAÇ 🍚

**SUTLAC — Stop Using Terrible Languages And Compilers.**

> **One Core. Many Forms.**
>
> Less debugging. More dessert.
>
> Born in Türkiye. Baked for the world.

Formerly Rust Evolution. Named after Turkish rice pudding. The name is a joke; the engineering is not.

SÜTLAÇ is a programming-language research project. Its independent Fırın compiler experiment emits Linux x86-64 ELF executables directly from a verified, bounded stack IR, without generating Rust or invoking rustc for the compiled program. The older Rust-generating prototype remains on main.

**Status (2026-12-07): research, not a production release.** The newest independently tested native candidate is V46, in [draft PR #192](https://github.com/Naveax/Sutlac/pull/192). This README is on main; the native research sources remain in their experimental branches. No independent compiler binaries or general-purpose language release are implied by this update.

[What works today](#what-works-today) · [Try Fırın V46](#try-the-native-research-compiler) · [Benchmarks](#measured-benchmarks) · [Evidence and limitations](docs/FIRIN_EVIDENCE.md) · [The kitchen](#the-kitchen-planned-ecosystem) · [The roast](#the-totally-unofficial-programming-language-roast)

## What works today

| Area | Implemented and tested in the native research lane |
| --- | --- |
| Fırın frontend | Bounded unsigned integers (u8/u16/u32/u64), booleans, typed locals, arithmetic, comparisons, casts, branches, while loops, direct function calls and bounded arrays. |
| Native backend | C17 bootstrap; direct Linux x86-64 ELF64 machine code; Linux syscalls for binary input/output and exit. |
| Tarçın optimizer | Constant folding, bounded constant function evaluation, inlining, dead stores, invariant hoisting, common expressions, register-aware selection, immediate strength reduction and bounded multiplication synthesis. |
| Loop/array transforms | Strict matched affine loops, array composition and virtual arrays, selected streaming hashes, progression and recurrence lowering. |
| SIMD | SSE2, AVX2 and AVX512F for supported matched loops; CPUID/XGETBV guards and scalar fallback; measured SIMD threshold profiles. |
| V45 | Fused LEA for a restricted recurrence with multipliers 1/2/4/8; zero multiplier elimination. Initial regressions rejected; repaired candidate independently passed. |
| V46 | Constant-work XOR reduction for progressions with stride zero or signed powers of two; other strides keep the previous iteration path. |
| Terazi evidence | Differential scalar oracles, GCC/Clang bootstrap matrix, paired raw-clock and invariant-TSC measurements, host/source-bound profile selection, reference C/C++/Rust comparisons. |

Fırın is currently a bounded experiment, not the full SÜTLAÇ language. The source limit is 65,536 bytes, IR limit 8,192 instructions, local bank 9, function limit 16, arguments 4, arrays 4 and total array elements 4,096. See the [exact V46 source](https://github.com/Naveax/Sutlac/tree/ce08371e7b18bc21137bc6c880f0a218ef1c8687/experiments/firin-native-v46) for actual limits, supported syntax and implementation. There is no general-purpose allocator, ownership system, concurrency model, package manager, stable ABI, GPU/WASM backend or Windows/macOS native target demonstrated by this lane. The legacy language has a separate feature set.

## Try the native research compiler

Linux x86-64, with GCC or Clang and Python 3 for the tests. The source is on the exact experimental revision, not on main.

```sh
git clone https://github.com/Naveax/Sutlac.git
cd Sutlac
git checkout ce08371e7b18bc21137bc6c880f0a218ef1c8687
cc -std=c17 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -pedantic -O2 \
  experiments/firin-native-v46/firin_v46.c -o firin
cat > example.stc <<'EOF'
let n=input64
let i=0
let total=0
while i<n
set total=total+i
set i=i+1
end
write64 total
exit 0
EOF
./firin example.stc -o example
python3 -c 'import struct,subprocess; print(struct.unpack("<Q",subprocess.check_output(["./example"],input=struct.pack("<Q",10)))[0])'
```

Expected result: `45`. The native program uses binary little-endian 64-bit input/output, not a text console interface. Output paths must not already exist.

```sh
python3 experiments/firin-native-v46/test_v46.py
python3 experiments/firin-native-v46/bench_tsc.py
```

These are research commands from the pinned source and test layout, not a released installer or a claim that every machine reproduces the hosted timings.

## Measured benchmarks

### Independent rival comparison (V40, V39 compiler)

Same pinned AMD EPYC 7763 runner, 20,000-iteration input, median of 101 body measurements. Best rival per row among GCC, Clang, G++, Clang++ and Rust; equivalent reference implementations, not a universal language ranking.

| Workload | Fırın (ns) | Fastest rival (ns) |
| --- | ---: | ---: |
| Array composition | 531 | 531 |
| Array state | 5,601 | 5,550 |
| Register | 12,734 | 12,764 |
| Constant function | 18,905 | 18,935 |
| Constant expression | 18,916 | 18,966 |
| Invariant | 18,895 | 18,925 |
| Repeated expression | 12,744 | 12,774 |
| Independent arithmetic | 5,029 | 7,665 |
| Multiply by 45 | 25,067 | 25,097 |
| Multiply by 81 | 25,057 | 25,087 |

[V40 run 47863531879](https://github.com/Naveax/Sutlac/actions/runs/47863531879): 20/20 within 5% of fastest rival across two AMD hosts; 2,376/2,376 checksum checks; 4,620 candidate builds. Small differences can be noise.

### Latest V46 ablation (same compiler and host, not rivals)

AMD EPYC 9V74, 201 samples, 20,000 iterations. Compare the same V46 compiler with the closed-progression pass disabled and enabled.

| Workload | Pass disabled (ns) | Pass enabled (ns) | Speedup |
| --- | ---: | ---: | ---: |
| Zero stride | 1,482 | 361 | 4.11x |
| Unit stride | 1,473 | 390 | 3.78x |
| Negative unit stride | 1,443 | 390 | 3.70x |
| Stride 256 | 1,412 | 380 | 3.72x |
| Stride -256 | 1,432 | 380 | 3.77x |
| General progression | 1,382 | 1,392 | 0.99x |

[V46 run 47870256328](https://github.com/Naveax/Sutlac/actions/runs/47870256328): 6/6 native jobs and benchmark passed. General CI also passed on [run 47870256098](https://github.com/Naveax/Sutlac/actions/runs/47870256098). The optimized native jobs also checked very large counts, including 2^64-1 iterations, without iterating each element.

### Fivefold target: not achieved for runtime

The research goal is at most 20% of the fastest equivalent rival time on every tested workload, with correctness first. In the first strict V41 fivefold run, compilation reached **20/20** cases (excluding offline tuning cost), kernel execution **0/60** and process wall time **0/60**. The runtime goal remains **NO-GO**. Later SIMD and closed-form ablations do not establish a new rival comparison.

[Strict fivefold run 47865082747](https://github.com/Naveax/Sutlac/actions/runs/47865082747) · [Full evidence, limitations and failure history](docs/FIRIN_EVIDENCE.md).

No timing is a guarantee of universal superiority, safety or production readiness. Clock and process-launch costs are not subtracted.

---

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

SÜTLAÇ's long-term goal is one semantic core, multiple source presentations, lower ceremony, explicit costs, verifiable semantics and native performance. The complete platform is a design goal, not an inventory of shipped tools. [Independent compiler design](https://github.com/Naveax/Sutlac/blob/d0cdb95d0e0b32e4aebb10df8a472fd019fd28b2/docs/SUTLAC_INDEPENDENT_COMPILER.md) · [Multilingual design proposal](https://github.com/Naveax/Sutlac/pull/161) · [Omni Vision](docs/OMNI_VISION.md).

### Research and future components

Fırın and Tarçın are working bounded native experiments. Hamur multilingual syntax, Kaşık package management, Kazan migration, Köprü interoperability, Usta AI engineering, Pirinç standard library, Süt optional runtime, Kepçe debugger, Tepsi build/deployment, Mutfak studio and Ocak GPU are proposed components, not released tools. The proposed `sutlac` CLI, manifests, locale packs and project layout are not currently implemented as a complete toolchain.

### Legacy prototype (on main)

The following section describes the existing Rust Evolution v0 implementation, not the independent Fırın compiler.

#### Legacy compiler path

The legacy pipeline remains:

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

#### Legacy implemented core

The legacy accepted language includes, among other validated slices:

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

#### Legacy example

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

#### Legacy commands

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

##### Fast edit-run cache

`evo run` validates the current source and generated Rust on every invocation, then reuses a verified native artifact when all compilation-relevant identity data still matches. A warm cache hit does not invoke rustc compilation.

The cache uses deterministic per-user storage or the `EVO_CACHE_DIR` override. Exact identity files are verified in addition to the cache index; corrupt or incomplete entries fail closed to recompilation. `--no-cache` forces a cold compile path.

See `docs/FAST_EDIT_RUN_CACHE.md` for locations, invalidation inputs, limits, safety boundaries, and the controlled Ubuntu turnaround evidence.

##### Verified build artifact cache

`evo build` also keeps full frontend validation/lowering/codegen on every invocation. For an exact unchanged compilation identity, it may reuse a verified native artifact from the separate `build-cache-v0` tooling cache and copy it to the requested output path without invoking rustc compilation.

The cache verifies exact Evolution source, exact generated Rust, compiler/configuration identity, completion state and a regular non-symlink native artifact. Corrupt/unavailable cache state fails closed to normal compilation. `--no-cache` bypasses lookup and publication.

The accepted final PR #81 evidence measured **17.177 ms** warm cached median on the controlled Ubuntu Enums v0 fixture versus the accepted #76 **96.986 ms** uncached warm baseline, with exact warm rustc compile count **0** and correctness **PASS**. Final PR CI #338 and post-merge main CI #339 were green on Ubuntu, Windows and macOS. Timing is supporting evidence; zero compilation plus correct output is the hard gate.

See `docs/BUILD_CACHE.md` for cache layout, identity, failure behavior, limits and retained evidence.


## Engineering principles

- Correctness before speed; record failed experiments and negative results.
- No hidden allocations, cloning, dynamic dispatch, reference counts or mandatory managed runtime in zero-cost features.
- Preserve legacy semantics and distinguish experimental Fırın behavior from future language design.
- The 5x goal is a research acceptance gate, not a marketing claim.
- Stable main and focused experimental branches; no duplicate CI for identical SHA/workflow/input.

## Continue development

Read [AGENTS.md](AGENTS.md), [project state](docs/PROJECT_STATE.md), [next action](docs/NEXT_ACTION.md) and [Fırın evidence](docs/FIRIN_EVIDENCE.md), then inspect live PR/CI state. The legacy specification remains [LANGUAGE_SPEC_V0](docs/LANGUAGE_SPEC_V0.md). See [benchmark policy](docs/BENCHMARKING.md), [legacy performance contract](docs/PERFORMANCE_CONTRACT.md), [cost model](docs/COST_MODEL.md), [roadmap](docs/ROADMAP.md), [decisions](docs/DECISIONS.md), [profile model](docs/PROFILE_MODEL.md) and [language research](research/languages/README.md).

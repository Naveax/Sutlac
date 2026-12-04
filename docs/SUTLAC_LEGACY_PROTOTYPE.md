# Legacy Rust Evolution prototype — current executable commands

This page preserves the existing prototype's actual commands and historical cache evidence. It is not the standalone SÜTLAÇ/Fırın compiler installation guide. See [independent compiler direction](SUTLAC_INDEPENDENT_COMPILER.md).

### 1. Get the current compiler running

The kitchen has a new name, but the oven is still the existing Rust-backed `evo` executable. All commands on this page use the existing prototype. Run them from the repository root. Install Rust via rustup first; the repository pins Rust **1.98.0** with rustfmt and Clippy.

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

Optional report directory: `--out target/my-benchmark-report`. The strict mode reports PASS / FAIL / INCONCLUSIVE; `--report-only` is for collecting evidence, not a passing performance gate. See [Benchmarking](BENCHMARKING.md). Use a controlled host for performance conclusions.

### Fast edit-run cache

`evo run` validates the current source and generated Rust on every invocation, then reuses a verified native artifact when all compilation-relevant identity data still matches. A warm cache hit does not invoke rustc compilation.

The cache uses deterministic per-user storage or the `EVO_CACHE_DIR` override. Exact identity files are verified in addition to the cache index; corrupt or incomplete entries fail closed to recompilation. `--no-cache` forces a cold compile path.

See `docs/FAST_EDIT_RUN_CACHE.md` for locations, invalidation inputs, limits, safety boundaries, and the controlled Ubuntu turnaround evidence.

### Verified build artifact cache

`evo build` also keeps full frontend validation/lowering/codegen on every invocation. For an exact unchanged compilation identity, it may reuse a verified native artifact from the separate `build-cache-v0` tooling cache and copy it to the requested output path without invoking rustc compilation.

The cache verifies exact Evolution source, exact generated Rust, compiler/configuration identity, completion state and a regular non-symlink native artifact. Corrupt/unavailable cache state fails closed to normal compilation. `--no-cache` bypasses lookup and publication.

Historical accepted evidence, not a fresh measurement of the SÜTLAÇ branding revision: final PR #81 measured **17.177 ms** warm cached median on the controlled Ubuntu Enums v0 fixture versus the accepted #76 **96.986 ms** uncached warm baseline, with exact warm rustc compile count **0** and correctness **PASS**. Final PR CI #338 and post-merge main CI #339 were green on Ubuntu, Windows and macOS. Timing is supporting evidence; zero compilation plus correct output is the hard gate.

See `docs/BUILD_CACHE.md` for cache layout, identity, failure behavior, limits and retained evidence.


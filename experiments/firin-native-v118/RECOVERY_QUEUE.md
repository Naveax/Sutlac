# FIRIN 5× recovery queue — V118+

## R07 native confirmation / R09 restricted XOR-affine phase proof — 2026-12-09

R07 #299 exact 881252da9e31f6d0481209717cfcefcd90b22809 run 48273365563 raw jobs 148196662854/148196663018 each V124_MOD_CYCLE_NATIVE 1856 PASS 14 byte_equal plus R07_MODULO_NATIVE direct=66048 huge=257 split=257 edges=1802 PASS. Total emitted 3712 differential and 28 byte_equal; benchmark jobs 148196922815/148196922830 in progress. Native scoped PASS, ledger unchanged.

R09 test_xor_affine_phase_model.js: exact recurrence t=((t XOR key)*m+i) mod 2^64; eligible key bits only 0..3 and optional bit63, otherwise fallback. Delta=(low XOR key_low)-low+key_high modulo 2^64. Low-state and counter phase (16*16) bound repeat detection; each step is affine on full (t,i,1), compose exact cycle and exponentiate. Independent 16-step phase map with matrix binary lifting, literal direct comparison. Actual model 4992 direct, 832 huge, 832 split, 4 fallback checks = 6660 PASS. No claim for arbitrary XOR keys or generic hash, no native integration/timing. Existing paths untouched. R08 head d5d06890f8d7182cd0db99e5f03dcd532355fd5b preserved, new independent research branch experiment/firin-r09-xor-affine-phase; no new PR or CI while #299 active. Ledger 292/2700 unchanged.

## R07 frozen metric breakthrough / R09 standalone native proof — 2026-12-09

R07 exact 881252da9e31f6d0481209717cfcefcd90b22809 raw benchmark jobs 148196922815 (GCC),148196922830 (Clang), 36 rows each; each V124_REPORT_VERIFIED body=12, native=12, Python=0, compile=12. All six small constant moduli n=20000/32749 pass 5x against every rival, and 24 native criteria pass across bootstraps. GCC n32749 mod3 84146->253 ns vs fastest80059, mod5 84138->285 vs77866, mod6 92539->320 vs92581, mod7 100947->368 vs117750, mod9 84146->310 vs77866, mod10 92549->383 vs92580. Clang similarly. Three short cases per bootstrap >10% regression; unsupported wide/257/65537 remain open. Scoped 48 new noncompile candidate passes, not canonical integrated ledger credit until R13/R14 independent aggregate verifies unchanged profile and regression gates. Canonical ledger 292/2700; candidate provisional 340/2700 if all 48 reproduce, not promotion. Floor/GF2 previous runs active at decision.

R09 xor_affine_phase.c constant-space Brent low-state detector, exact affine composition and 16-state independent 3x3 map lifting oracle. Local actual GCC 14.2 and Clang17 with -std=c17 -O2 -Wall -Wextra -Werror -pedantic -fsanitize=undefined each R09_XOR_AFFINE_NATIVE direct=53248 wide=6656 split=6656 guard=59 PASS (66619 per compiler, 133238 total). Tested Git blob f599ee5237fb64daac3287551e80f43057445c6b. Native emitter and timings OPEN. No new PR or CI while #299 active.

## R09 restricted odd-multiplier native emitter — 2026-12-09

Added --xor-phase-v126 and stats in existing dependency recurrence matcher, after existing zero/high-bit odd affine path. Positive trip >=1024, odd multiplier, only key bits0..3/63 and nonzero low nibble; no effects, interior entry or timer crossing. Low (state,counter) mod16 map is a permutation, period<=256; compose A,B,C,D directly in private empty-expression scratch slots, exponentiate exact cycle and execute tail. Guards preserve old paths and source locals; no optional ISA or generic hash claim. Actual JS validation of exact restricted algorithm: 32768 exhaustive low-state permutation cases (observed max period 32), 8192 direct full-width value checks, 1024 huge split checks = 41984 PASS. Added independent native matrix oracle, runtime key fallback and disabled byte equality test/workflow; emitted machine code not executed. Prior Floor 48273366124 active; no new PR/CI. R08 unchanged, ledger 292/2700 canonical and V124 48 scoped candidate gains unchanged.

## R08 activation / R09 frozen benchmark gate — 2026-12-09

#299 exact 881252da9e31f6d0481209717cfcefcd90b22809 all eight workflows terminal SUCCESS. Opened draft #300 once for R08 exact d5d06890f8d7182cd0db99e5f03dcd532355fd5b. R09 independent preparation: 60 frozen families (constant_call, constant, super45, super81, dep0, dep1, dep2, dep4, dep8, lea7, lea11, lea13, lea17, lea19, lea21, lea37, lea41, lea73, chain3, chain6, chain12, dep6, dep10, dep12, dep16, dep24, dep256, dep65536, dep4294967296, dep9223372036854775808, dep18446744073709551614, odd0, odd1, odd2, odd3, odd4, odd5, hash0, hash1, hash2, hash3, hash4, hash5, hash6, hash7, hash8, parallel14, parallel22, parallel23, parallel26, parallel29, parallel33, parallel38, parallel39, parallel42, parallel43, parallel49, parallel74, parallel75, parallel77), 180 scored rows per bootstrap, three disjoint deterministic shards, original 101/31/101/5 samples and all five rivals, frozen eight source pins and independent wrapping literal checksums. Four fixed extra low-mask diagnostic inputs across super45/super81 separate from frozen ledger; no changes to frozen inputs. Site count compile-time only; route model is not runtime instrumentation. Frozen keys usually cannot use restricted low-nibble path, so diagnostics are not counted as accepted frozen performance. Native prerequisite, no execution yet, no additional PR/CI. Canonical ledger 292/2700, V124 scoped candidate gains 48.

## R09 activation reconciliation — 2026-12-09

#300 exact f20346a00dd9ab1593d676614be39d7870a4a9de eight workflows terminal SUCCESS; R08 queue reconciliation preserved verbatim and R09 append retained. No promotion, no merge/force push. Prepare one new draft PR for native and frozen gate; V125 no new performance credit.

 
Frozen acceptance: V117 exact cae583b7216b4210c0716eecb9272040c42815c2, run 48089319859, verified aggregate artifact 16214292557. All five rivals GCC, Clang, G++, Clang++, rustc; unchanged inputs, semantics, timing boundaries and optimization flags. Main remains frozen. No benchmark training, hard-coded input answers, removal of failed workloads, target relaxation, or substitution of diagnostic metrics for acceptance. A CI success is not a performance PASS.

## Acceptance debt ledger

| Family/metric | PASS / total | Remaining |
|---|---:|---:|
| Classical compile | 258 / 258 | 0 |
| GF2 compile | 30 / 30 | 0 |
| Classical body | 4 / 774 | 770 |
| GF2 body | 0 / 30 | 30 |
| Native process | 0 / 804 | 804 |
| Python subprocess wall | 0 / 804 | 804 |
| Total | 292 / 2700 | 2408 |

Exactly 5x means 5*T_firin <= min(T_rivals) for each individual frozen row and metric, not averages. Keep every old path and explicit disable flag. Opt-in until independently accepted. Prior measurements are historical evidence; do not retrofit new results into them.

## Execution queue

Each lane requires: exact frozen inputs, independent oracle including wrap/traps/observable state, actual disassembly, unmodified baseline + five independent rivals, balanced same-host raw samples, compile/native/body/process costs, fallback and byte identity for unrelated/disabled paths, explicit status. Use small correctness-first targeted workflows before a whole-suite gate. Parallel lanes may proceed when CI is active; never duplicate the same SHA/workflow/input. The schedule labels are work-package identifiers, not release dates or promises.

| ID | Priority | Workload coverage | Candidate mechanisms | Specific exit/next decision |
|---|---|---|---|---|
| R01 V118 | P0 | simd_add_127/512/2048/4096 | prove affine array producer + reduction, eliminate materialization, triangular sum modulo 2^64 | new implementation in PR; 24 ADD and 24 XOR control rows over two bootstraps; correct index/accumulator/bounds; 4096 target example 48.4 ns |
| R02 V119 | P0 | simd_xor_127/512/2048/4096 | reuse exact floor parity for affine sequence, direct SIMD-generated values for small n, signed/lowbit guards | beat physical baseline; 4096 target example 51.4 ns; preserve full u64 wrap, live locals and OOB |
| R03 V120 | P0 | dual_same, dual_adjacent, dual_different | producer-consumer fusion, no materialization, shared i^2, preserve unequal index stride and two separate reduction counts; SIMD register accumulation | 2048 example target 178.2 ns; 1023 target 138.2 ns; compare against already-fused C/Rust references |
| R04 V121 | P0 | array, array_state, cell_add/sub/xor/mul, reuse2/4/8, ssa_mem_1/8/32/128 | symbolic affine/polynomial/constant arrays, store-to-load forwarding, alias guards, virtual keys, memory effects analysis | verify mutated/escaped aliases, bounds, traps, and register pressure; physical memory fallback |
| R05 V122 | P0 | GF2 all 15 frozen exponents x 2 bootstraps | GFNI matrix factorization in registers, PCLMUL/VPCLMUL with cached exact CPU guards; avoid large table memory traffic | no CPUID in hot loop where possible, feature-masked fallback, zero and max exponent, 32749 target 292.4 ns on historical Clang runner |
| R06 V123 | P0 | GF2 sparse/dense/wide/fused | minimal addition chains, complement modulo proven period, polynomial window and dependency-chain reduction | compare group/sparse, field and all older options; keep matrix4/2/hybrid as research (not promoted) |
| R07 V124 | P0 | mod_const_3/5/6/7/9/10/257/65537, mod_runtime_one/mask/small/wide | reciprocal and magic reductions, bounded finite-state transitions with counter phase, Barrett where valid | modulo zero trap exact, wrapping addition before modulo; no unsafe assumption of periodicity |
| R08 V125 | P0 | fib_compact, coupled_compact, affine_sum/cancel/bias/multi, register, repeated, invariant | affine/matrix jump, exponentiation decomposition, finite-state and recurrence specialization, verified fallback for nonlinear state | all arbitrary u64 inputs and zero/huge counts, no assumptions on secret/unknown runtime data |
| R09 V126 | P0 | dep*, lea*, super45/81, chain3/6/12, odd*, hash*, parallel*, constant, constant_call | bounded bit-vector equivalence rewrites, strength reduction, arithmetic factorization, algebraic recurrence proofs; no generic cryptographic hash shortcuts | verify all rewrite laws; use ISA cost not instruction count alone |
| R10 V127 | P0 | ssa_dag_*, ssa_seq_*, identity_factor/square/cross/mutation, cfg_loop/backedge, ipa_projection | SSA value numbering, dead-store and liveness, affine summaries, equality saturation with budgets, register allocation and scheduling | exact branch effects and trap behavior, preserve compile 5x |
| R11 V128 | P0 | scheduled*, large22, largegold, largeneg | exact floor parity, adaptive cost based on count/stride, reverse/exact ablations; isolate historical Adapt12 guard failures | all previous 504 floor rows and exact regression replay; reject unproven cost selector |
| R12 V129 | P0 | native process 804 + Python subprocess 804 | isolate kernel launch floor, syscall batching only where semantics permit, stack/page touch elimination, minimal ELF, syscall/clock diagnosis | original posix_spawn+waitpid and subprocess boundaries unchanged; if floor exceeds target, record evidenced blocker; no fictitious PASS |
| R13 V130 | P0 | all 804 body rows, 288 compile rows | unified opt-in cost dispatcher; combine proven engines, no hidden training; test pairwise interaction | whole-suite independent profile frozen before execution; all 2700 criteria and guard regressions |
| R14 continuous | P1 | empty control and all tiny workloads | measure independent minimal no-op and clock floor, symmetric TSC/vDSO diagnostic (not scored acceptance), quantify shared measurement overhead | separate instrumented diagnostic from original acceptance, no subtraction or cherry-picking |
| R15 continuous | P1 | compile all | preserve compile advantage with pass budgets, shared proofs, deterministic caching within a compiler invocation | >=5x on every original compile case and stable no-opt outputs |

## R10 V127 pure SSA XOR parity — 2026-12-09

R09 exact 2308dc432b33a4773230689ac3f77d6f659c7616 verified unchanged. #300 R08 exact d5d06890f8d7182cd0db99e5f03dcd532355fd5b open, no run visible at start; no duplicate activation. Added opt-in --ssa-parity-v127: bounded exact repeated contiguous t<-t XOR E, pure u64 LOAD/ICON/ADD/SUB/MUL/XOR, independent of t, identical op/arg sequence, no intervening state mutation, interior jump or timer crossing. Even run emits nothing; odd run emits E once and XOR. Preserves all source locals and source reads/writes, rejects trap-capable/memory/call or changed expressions. Bounded 64 IR expression, depth5,1024 repeats. Actual JS arithmetic parity model 8192 PASS; not native code proof. New native gate 12 repetition counts, 64 full-width inputs each, two live outputs, 5 negative/disabled byte comparisons. Native selection may be bypassed by legacy SSA generator; frozen DAG benchmark and broader R10 SSA remain OPEN. No PR or CI while #300 pending. Canonical 292/2700 unchanged.

## R08 reconciliation / R10 frozen SSA gate — 2026-12-09

#300 mergeable=false, no runs; actual common ancestor 29f3a07ca1ba8abd5e4105731048fd01cad4b2c3, both R07/R08 appended recovery queue at EOF. R08 f20346a00dd9ab1593d676614be39d7870a4a9de retains all history and copies R07 correction verbatim at EOF, R08 entries moved before R07 final benchmark section. GitHub mergeable=true, eight workflows visible including V125 48276834658 active. No merge or force push. R10 adds all 19 frozen SSA/DAG/sequence/memory/identity/CFG/IPA workloads, 57 independent scored rows per bootstrap, original 101/31/101/5 sample counts, five rivals, eight pinned sources, independent literal u64 checksum oracle. SSA DAG even-repeat compile-time site and removed count required; all unoptimized cases retained. Native prerequisite, no executed benchmark. Canonical ledger 292/2700; V124 48 scoped candidate gains unchanged. Future branch queue reconciliation required before opening descendant PRs.

## R10 auto-SSA selection reachability — 2026-12-09

Actual compiler source review found auto_math_policy can select native_ssa_generate before generate_body, bypassing R10 parity emitter. Split pure match from emit; preflight only complete pure contiguous parity body with matching final local output, no arrays/functions or explicitly selected SSA. For this opt-in shape skip automatic backend selection and use existing direct body emitter; rejected shapes retain original policy. No change to frozen inputs, profile, explicit SSA or disabled flags. Native proof and actual benchmark remain OPEN. #301 prior Floor still active at initial check; no duplicate run or new PR.

R10 follow-up: native differential fixture exposes both t and n. Preflight permits a nonempty suffix of LOAD/WRITE pairs followed by literal EXIT, first output the transformed local, preserving all remaining outputs. Existing timed verifier still requires one output. Pending emitted verification. Downstream R11/R12/R13 must reconcile this exact code before activation.

## R10 activation — 2026-12-09

#301 exact 2bbf716b1ac28ba95984d82ca81a9d4dd4a4da43 all eight workflows terminal SUCCESS, including Floor 48279809326. R09 benchmark 360 frozen rows body/native/Python 0/360, compile120/120, eight separate 5x diagnostic body passes only. Preserve base queue verbatim, R10 appendix inserted in unchanged context to avoid EOF conflicts. No merge or force push. R10 native and all 19 frozen family gates pending; canonical 292/2700 unchanged.

## Workflow and decision rules

1. Start with exact current main/branch/PR/diff/issue and active workflows. Do not modify main or merge. Mark only verified changes DONE; every lane is otherwise OPEN or EXPERIMENTAL.
2. First complete R01 native and frozen comparison. Use its exact results to design R02/R03. While waiting, independent R14 or analysis is allowed; avoid triggering the same costly suite twice.
3. Keep old candidate flags. A failed hypothesis is retained, not forced as default. No fixed per-benchmark filename, hidden workload ID, fixture-specific answer, or recorded-input tuning.
4. In each report, give exact SHA, raw logs/artifacts, acceptance debt by metric and workload family, blockers and next independent task.
5. At final acceptance, run the original frozen suite against all rivals unchanged and strict aggregate validator. If shared OS or timer floor makes a row unattainable, retain NO-GO and report the evidence; a diagnostic or alternative interface cannot replace that row.

## Verified R01/R02 evidence — 2026-12-09

Exact 1d95b52718da35b6afc2ff6512ea463bd09eb902, run 48232729224. Native jobs 148060304276 and 148060304691 each report V118_NATIVE 1302 PASS 49 byte_equal and V119_NATIVE 1302 PASS 49 byte_equal. Benchmark jobs 148060493499 and 148060493547 each emit 24 rows; zero V119 fivefold rows. R01/R02 scoped native validation complete, performance acceptance OPEN. XOR 4096 full GCC bootstrap 1846 -> 1289 ns, Rust 1013 ns; Clang bootstrap 1839 -> 1289 ns, Rust 934 ns. No ledger credit.

Next R02 candidate: independent four-lane scalar progression, then SIMD progression if register allocation permits. For lanes j=0..3 use a_j=y+j*x modulo 2^64; advance each by 4*x and XOR each lane independently, then combine lane accumulators and process n mod 4 tail. This removes serial XOR dependence and allows independent additions; preserve zero, wrap, bounds and live indices. Compare with existing scalar path and all rivals; do not promote without measured evidence. R03 remains independently open.

## R02 independent research — 2026-12-09

Added xor_progression.c: standalone SSE2 four-value progression and exact floor-parity model with constant-low-bit factorization and +/-power-of-two closed form. Local GCC and Clang -O2 -std=c11 -Wall -Wextra -Werror -fsanitize=undefined each passed 103072 cases (93072 differential cases plus 10000 huge-count split invariants). This is model-only evidence, not native emitter integration, independent rival timing or frozen acceptance. Keep R02 OPEN; V119 scalar remains untouched. No ledger credit. Next: independently measure these candidates and prove native register/flag lifetimes before opt-in emission.

## R02 native SSE2 candidate — 2026-12-09

Opt-in --xor-array-v119-sse2 reuses pair_vector_consume after the same six-distinct-u64-local and private affine-array proof. Producer index is temporary until its proven final assignment; original accumulator, both indices, wrap and OOB semantics remain required. V119 scalar emission remains the default for its existing flag. Added candidate-specific native checks (including 0..9 counts and all tails), fallback byte equality and the existing balanced frozen SIMD benchmark comparison with all five rivals. Status EXPERIMENTAL: hosted native correctness and performance pending. No ledger credit; no change to frozen inputs, rivals or timing boundaries.

## R02 verified SSE2 and R03 independent model — 2026-12-09

Exact c382dfc8336208d16441d8633f1a25a54b70afc3, run 48246168024: native jobs 148105081365/148105081778 each V119_SSE2_NATIVE 3672 PASS 85 byte_equal; benchmark jobs 148105407906/148105407975 24 rows each, zero SSE2 fivefold rows. XOR 4096 full Clang bootstrap V117 1840, scalar 1298, SSE2 710, fastest rival rustc 964 ns; GCC bootstrap 3645, 1902, 841, rustc 1742 ns. Native scope PASS; performance OPEN. No ledger credit. Floor run 48246168009 and GF2 run 48246168015 still active at decision.

R03 independent model test_dual_model.py: four-lane square recurrence q+=delta, delta+=32; shared square producer for same/different arrays, stride-2 sum and full XOR, no materialization. Local Python execution R03_MODEL 41616 PASS, blob f2512e6045ba14e1ffb9fe7f03f9362864442475. Diagnostic only: 31616 differential cases plus 10000 full-width recurrence cases. Native proof/matcher, register allocation, disassembly and frozen benchmark OPEN. Work isolated on experiment/firin-r03-dual-model without opening another PR while unrelated costly workflows remain active. No changes to frozen acceptance or prior paths.

## R03 V120 native SSE2 candidate — 2026-12-09

Added opt-in --dual-square-v120: strict private producer and ADD/XOR consumer matcher, same/different arrays and adjacent unit-stride loops. SSE2 two-lane square recurrence, shared producer, scalar tail, bounds/zero and all six local identities preserved. The actual frozen adjacent fixture is two unit-stride loops; nonunit strides intentionally fall back. Added test_dual_native.py for exact output, full live locals, short read, OOB, disabled flags and negative shape equality. This native source/test is EXPERIMENTAL and not yet executed; no acceptance credit. R02 floor run 48246168009 remained active at start; no extra PR or workflow trigger in this work package.

## R03 hosted gate prepared — 2026-12-09

PR #294 parent exact c382dfc8336208d16441d8633f1a25a54b70afc3 has all five workflows completed SUCCESS (including Floor 48246168009). New R03 correctness-first hosted gate uses GCC/Clang, exact checkout, native output/oracle/fallback tests before any benchmark. Targeted dual comparison uses unchanged V110 fixture input generation, rival flags, timer and 101 retained balanced samples after five warmups; retains all six final-input correctness checks and times the three final scored inputs per family. Raw samples and per-rival ratios retained, 9 rows per bootstrap. This is body-only targeted evidence, not full acceptance. R03 EXPERIMENTAL, no ledger credit until results verified.

## R04 independent single-store virtual cell — 2026-12-09

R03 exact 17b43f0606edefe9752ced4d4cfcd4ddc8283dfc PR #295 run 48248577766 native GCC job 148113049690 and Clang job 148113050097 queued at decision. No duplicate CI or change to #295 HEAD. R04 research model test_single_cell_model.js removes physical zero-filled array after one proved store; resolves same/different runtime indices, preserves unconditional store trap and conditional positive-trip load trap, nonzero start, unsigned wrap, ADD/SUB/XOR and MUL power. Executed actual model functions in JavaScript: 81000 differential cases and 40006 full-width split/edge invariants, all PASS. Not native emitter or frozen performance evidence. Existing invariant_cell_loop already reduces trips but retains physical store/load; next candidate must prove sole private store, no escape/observable array and preserve all live locals before virtualizing. R04 OPEN; ledger unchanged. Research branch experiment/firin-r04-single-cell-model, no PR while R03 CI active.

## R03 verified native / R04 native candidate — 2026-12-09

R03 exact 17b43f0606edefe9752ced4d4cfcd4ddc8283dfc run 48248577766 native jobs 148113049690/148113050097 each 4128 PASS 231 byte_equal. GCC benchmark job 148115050515 9 rows, zero fivefold; dual_different n=2048 V117 5299, V120 1052, rustc 1032 ns. Clang benchmark job 148115050495 not terminal at decision. No ledger credit.

R04 opt-in --virtual-cell-v121 implements the private single-store IR proof and register-only consumer: unconditional store guard, conditional read guard, exact runtime key alias or zero, unsigned count and modular ADD/SUB/XOR/MUL. Existing invariant-cell and physical fallbacks remain. Added test_single_cell_native.py with differential, maximum count formula, short-read and negative/fallback checks. Native tests not yet executed; EXPERIMENTAL. Kept on existing R04 branch while R03 CI active; no new PR or manual workflow. Frozen ledger unchanged.

## R03 terminal benchmark / R04 all-metric gate — 2026-12-09

R03 exact 17b43f0606edefe9752ced4d4cfcd4ddc8283dfc run 48248577766 completed SUCCESS. Clang benchmark job 148115050495 verified 9 rows, zero fivefold; dual_different n=2048 V117 2889, V120 1022, fastest rustc 807 ns. Combined R03 18 body rows, zero fivefold; 8256 native checks and 462 byte_equal. Performance OPEN. R04 adds correctness-first hosted workflow and test_single_cell_bench.py for all four cell families, original frozen three scored inputs each, 101 body, 31 Python process, 101 native posix_spawn+waitpid samples, 5 compile samples. Original helpers, rival flags, input generation and timing boundaries retained. Raw samples and per-rival comparisons retained. Targeted evidence only; 292/2700 frozen ledger unchanged. R03 Floor 48248577492 and GF2 48248577595 were active at start; no new PR until checking terminal status.

## R04 provenance gate — 2026-12-09

All six R03 workflows terminal SUCCESS; R04 previous HEAD 15c0a4f84e7e1f34bbcaa6cb968bc05827323317 had no runs. Eight V110 benchmark/reference/helper blobs verified identical to frozen V117 exact cae583b7216b4210c0716eecb9272040c42815c2. Added fail-closed report verifier: frozen blobs, exact head/bootstrap, all expected input bytes, row counts, raw sample counts, summary recomputation and separate fivefold result for each rival. Gate checks integrity, not performance acceptance. No native or benchmark PASS claimed before hosted results. Ledger unchanged.

## R04 native test harness repair — 2026-12-09

Exact c6ddfad0fd13cb3c670b57cf65c52e84d6d0bdaa, run 48253629713: GCC job 148129853926 and Clang job 148129854309 failed identically at test_single_cell_native.py line 48 before execution of the first candidate input. Both logged V121_FROZEN_BLOBS 8/8 MATCH. Frozen support.pack deliberately requires list, while test passed tuple. Benchmark job 148131013060 skipped; no native or performance acceptance. Fixed only the three test call sites to pack(list(args)); all original cases and assertions retained, frozen helper unchanged. Local Python reproduction of exact pack contract rejected the original tuple and round-tripped all 2088 generated differential/huge-count inputs after conversion. Serialization diagnostic only, not native correctness. New exact commit on existing draft #296; no manual rerun of previous SHA. R04 OPEN, ledger 292/2700 unchanged.

## R04 native recovery / R05 GFNI block model — 2026-12-09

R04 exact b85bd3a949a07c0e8f55690c0f69700860b36663, run 48255035357: native Clang job 148134531721 and GCC job 148134532220 each raw log V121_FROZEN_BLOBS 8/8 MATCH, V121_CELL_NATIVE 3240 PASS 172 byte_equal. Benchmark jobs 148134711903/148134711963 in progress at decision. Native scoped PASS, performance OPEN. No ledger credit.

R05 independent GFNI-compatible block model test_gfni_block_model.js: exact cyclic basis encode/decode matrices factorized into 64 8x8 blocks per direction; 512 bytes/direction versus 32768 bytes/direction for existing width8 table. No actual GFNI instruction execution yet. Executed exact model in JavaScript: 32768 exhaustive byte/block comparisons, 2068 transform roundtrips, 1020 independent full-width matrix-power jump comparisons, all PASS. Next: hardware GFNI operand convention verification, CPUID guard and native emitter cost comparison; no speed claim or acceptance credit. Research branch experiment/firin-r05-gfni-block-model; #296 unchanged while benchmark active. All previous candidates remain opt-in and frozen ledger unchanged.

## R04 terminal metrics / R05 actual instruction proof — 2026-12-09

R04 exact b85bd3a949a07c0e8f55690c0f69700860b36663, run 48255035357, all seven workflows terminal SUCCESS. Raw benchmark jobs 148134711903/148134711963 each V121_REPORT_VERIFIED {body_ns:0,compile_ns:4,native_process_ns:0,process_ns:0}. Combined compile 8/8, body/native/Python each 0/24 fivefold. Clang cell_add n=32749 native V117 64348, V121 58043, fastest g++ 257743 ns (4.44x); body V121 188 vs fastest 217 ns; Python V121 1249441 vs fastest 1475425 ns. Targeted evidence only; no ledger credit. R04 runtime OPEN.

R05 gfni_block_native.c actual local x86-64 GFNI+AVX2 instruction proof: GCC 14.2 and Clang 17, each -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined, 34096 hardware comparisons PASS and 14096 feature-mask fallback comparisons PASS. objdump shows VGF2P8AFFINEQB in both builds. Source blob 1e0f3c84a854eabb20dd4e7228e209710aa00391 verified against tested local file. CPUID leaf 7 ECX bit 8 and OS-aware AVX2 guard; scalar fallback stays outside target-attributed hardware function. Block table 512 bytes/direction. Standalone C test only, not FIRIN emitted instructions or frozen timings; native integration and comparative performance OPEN. No main edits or duplicate CI.

## R05 native emitter candidate — 2026-12-09

Actual local assembly transform (119 bytes, 544 bytes/direction including shuffle mask) and CPU guard (84 bytes) tested with GCC and Clang UBSan builds; each 34096 hardware and 14096 masked-fallback checks passed. Inline byte arrays use those assembled bodies; auditable assembly source and reassembly byte-equality gate included. New opt-in --gf2-field-gfni-v122 and --gf2-field-gfni-v122-mask use existing exact field polynomial composition and old scalar fallback, cached feature guard (CPUID GFNI/AVX2/PCLMUL/OSXSAVE/AVX and XCR0), no modifications to frozen profile. New targeted native test retains prior matrix oracle, copies 1/2/8, full-width exponents, masks and disabled-path byte checks. Emitter integration and hosted benchmark not yet verified; EXPERIMENTAL. Existing #296 seven workflows terminal SUCCESS. No ledger credit.

## R05 verified native / frozen four-metric gate — 2026-12-09

Exact 1163c48a5462d347485961280ec0516a18510c92, run 48264690526 jobs 148167004110/148167004557: both hosts advertise GFNI/AVX2/PCLMUL; each logs V122_BLOB_EXACT 119 84 for each mode and GF2_NEAR_NATIVE 6036 PASS 48 byte_equal for normal and mask. Combined 24144 native comparisons and 192 byte_equal; native scoped PASS. Performance OPEN.

Added bench_gfni_v122.py and correctness-first benchmark job: all 15 frozen rows per bootstrap, all four original metrics, original GF2 matrix generator, references and native launcher, 101 body, 31 Python process, 101 native and 5 compile samples. Ten source/input blobs matched frozen V117 exact cae583b7216b4210c0716eecb9272040c42815c2 via GitHub before commit; executable checksum verified against independent oracle and frozen bytes. Raw statistics and exact per-rival fivefold recomputed after report readback. Historical helper labels explicitly map to V122 candidate / V117 profile baseline; no old code or rival substituted. Prepared on separate branch while Floor 48264690236 and GF2 48264690506 active; no new PR/CI until existing runs terminal. Not executed yet; frozen ledger 292/2700 unchanged.

## R06 independent signed exponent recoding — 2026-12-09

R05 #297 exact 1163c48a5462d347485961280ec0516a18510c92 native terminal SUCCESS; Floor 48264690236 and GF2 48264690506 still active at decision. No duplicate CI. Added test_signed_exponent_model.js to existing preparation branch. Bitwise NAF via XOR of 3*n and n (65-bit signed digit positions, wide intermediate), choose minimum number of signed polynomial factors among forward binary, inverse binary, forward NAF and inverse NAF. Independently verified period and inverse over all 64 basis vectors; direct matrix power oracle for full-width exponents. Executed exact model: 76364 recoding checks and 828 matrix jump checks PASS, 64 period/basis checks PASS. On 10000 deterministic random full-width exponents, improved 9971, tied 29; factors 287864 -> 213426, maximum reduction 18. Operation-count comparison only against binary direction baseline, not existing near-power optimized path or elapsed performance. Selector runtime cost and native emission unverified; R06 OPEN. No change to frozen inputs or ledger.

## R05 benchmark activation — 2026-12-09

All eight #297 workflows on 1163c48a5462d347485961280ec0516a18510c92 terminal SUCCESS; preparation head 9dd7261ad8c8c041adf6ac3acfcfc9c7387946a6 had no runs. Strengthened V122 report validation to pin candidate/baseline identities, 210 correctness checks, all rival versions, executable provenance and identical five compile samples across repeated GF2 rows, independently regenerate reference source hashes outside measurement, and explicitly classify host feature presence versus HARDWARE_UNVERIFIED. No measurement boundary or input changed. Fast-forward existing draft #297 from previous exact head to new preparation descendant; no new PR or manual dispatch. New hosted results not yet verified. Frozen ledger unchanged.

## R06 standalone native C proof — 2026-12-09

R05 exact 68881a45714c1230ced9c081bc4de3dfc21740dc, benchmark workflow 48267130270 queued at start; no repeat. Added signed_exponent.c on separate R06 research branch. GCC 14.2 and Clang 17 each compiled exact source with -std=c17 -O2 -Wall -Wextra -Werror -pedantic -fsanitize=undefined; each output R06_SIGNED_NATIVE recodings=165536 jumps=6212 period=64 factors=2882563->2133011 PASS. Includes exhaustive 16-bit exponents, 100000 random full-width exponents, wide 65-bit signed digits, +/-33 around all powers of two, independent forward/inverse matrix oracle and period checks. Source Git blob 31f6841f51ae6b6664ec498990831209336be9c2. Polynomial factor count only vs binary direction, not elapsed performance. FIRIN native emitter integration and selector cost remain OPEN; ledger unchanged. No new PR while R05 active.

## R05 terminal rejection / R06 restricted native signed emitter — 2026-12-09

V122 exact 68881a45714c1230ced9c081bc4de3dfc21740dc run 48267130270 terminal SUCCESS. Raw benchmark jobs 148175864973 (GCC), 148175865006 (Clang) each V122_REPORT_VERIFIED body/native/Python 0/15, compile 15/15; host features present. GCC n=32749 V117 366 ns, V122 5025 ns, Rust 1399 ns; Clang V117 451 ns, V122 3144 ns, Rust 621 ns. V122 remains opt-in, reject promotion. Cold serialized CPUID/XGETBV and transformations are plausible contributors, not separately measured. No ledger credit.

R06 candidate --gf2-signed-v123 additive to --gf2-fuse-sparse-v116: only the forward, non-near, popcount>=8, d<2^63 path recodes using a=d>>1,b=d+a,q=a^b,p=b&q,m=a&q; if m=0 use original. Apply positive then negative masks with existing exact scalar Krylov polynomial core and no CPUID, preserve original near, sparse, inverse, high-bit, disabled and other explicit paths. Restricted machine-width formula actually checked in JavaScript 165726 cases PASS (including exhaustive 16-bit, 100000 full-width restricted randoms and power edges); native emitter unverified. Added matrix differential tests and opt-in correctness workflow. Candidate deliberately narrower than full R06 selector; threshold untrained heuristic; native runtime cost not measured. Existing #297 unrelated workflows active; commit only to existing R06 branch, no new PR or duplicate CI. Frozen ledger unchanged.

## R06 preflight and independent benchmark gate — 2026-12-09

R06 exact 0d535c860302039faeb4030acc1517f38ed6f324 has no CI; #297 Floor 48267130230 and GF2 48267130464 active, general CI 48267130224 queued. Fixed test generator invalid -1 from 2^8-257 by retaining only representable unsigned u64 inputs; every valid prior input and assertion remains. Source-level route model classifies all 15 frozen exponents, 0/15 predicted signed path, so a separate fixed eight-exponent diagnostic set is added (6/8 predicted signed). Classification is a model, not instrumented native branch proof. New bench_signed_v123.py preserves frozen ten blob pins, all five rivals, four timing boundaries, original raw sample counts, original V117 baseline; separate diagnostic rows never counted toward frozen acceptance. Native correctness prerequisite and raw report verifier; hosted execution pending. No new PR or CI while previous active; ledger unchanged.

## R07 independent bounded modulo recurrence — 2026-12-09

R06 exact 4126f9c8fb6d6a4f5abc217bc62f96e8c48c8ee2 has no hosted runs; #297 Floor 48267130230 in progress and general CI 48267130224 queued at decision, GF2 48267130464 terminal SUCCESS. Added test_modulo_cycle_model.js on experiment/firin-r07-modulo-cycle, based on R06 preparation head. Actual frozen recurrence t=((t^a)+i mod 2^64)%m. After first iteration t<m; for m<=257 choose B=next power of two >=m, H=a&~(B-1). Split absolute counter into no-wrap i<2^64-H-B+1, ambiguous band of at most B-1 indices, all-wrap i>=2^64-H. Within each uniform region state (t,i%m) is finite; skip exact repeated states. Ambiguous band executes original wrapping operation. Zero trips precede divide-zero trap, m=1 closed form, >257 returns fallback. Verified actual JavaScript model 3900 direct differentials, 422 edge checks, 360 full-width independent periodic map-power comparisons, 360 split invariants, 1 wide fallback; total 5043 PASS. No native integration, timing or frozen acceptance. Cycle bookkeeping can cost more than the original for short trips; native bounded memory and dispatch policy remain OPEN. Ledger 292/2700 unchanged; no new PR or CI.

## R07 standalone constant-space native modulo proof — 2026-12-09

Added modulo_cycle.c: Brent repeated-state detection for (t,i%m) with fixed 257-entry uint16_t reduced-xor table (514 bytes) instead of m*m history, conditional wrap correction and bounded exact ambiguous-band loop. Verified local GCC 14.2 and Clang 17 each -std=c17 -O2 -Wall -Wextra -Werror -pedantic -fsanitize=undefined, each R07_MODULO_NATIVE direct=66048 huge=257 split=257 edges=1802 PASS; 68364 checks per compiler. Covers every m=0..257, random u64 starting indices and values, independent full-period map exponentiation for near-UINT64_MAX iteration counts, zero trips, trap75 and wide fallback. Exact tested blob d2581b26d7a50d23191450b3f5fb71e42015bc60. No emitted code or speed measurement; constant space does not imply faster short loops. R06 PR pending previous Floor and general CI terminal. No duplicate CI. Frozen ledger unchanged.

## R06 native gate / R07 restricted runtime emitter — 2026-12-09

R06 exact 4126f9c8fb6d6a4f5abc217bc62f96e8c48c8ee2 PR #298 run 48269781318 native jobs 148184351688/148184351998 both exact raw V123_SIGNED_NATIVE 13580 PASS 40 byte_equal 256 eligible_inputs; total 27160 native differential checks, 80 byte_equal. Benchmarks 148184674673/148184674851 in progress. No ledger credit.

R07 V124 --mod-cycle-v124 opt-in native emitter in existing strict runtime remainder matcher. After zero/m=1/power-of-two paths, guards m<=10, trips>=256 and key+15+n nonoverflow; first transition uses original full-width modulo, then phase-block cycle history 80 bytes, original reciprocal arithmetic, skip exact period and use existing remainder fallback for tail. All early guards preserve source locals; stack restored before exit/fallback. Actual independent restricted JS model 6000 direct comparisons, 600 huge period-map oracle, 24 guard checks PASS (6624 total). This is narrower than standalone Brent model; m>10 and wrap regions intentionally remain old path, constant-modulus emitter not yet implemented. Added native correctness workflow and exact full-live-output test with huge trip and fallback cases; native emitter not yet executed. No new PR or CI while #298 active. Frozen ledger unchanged.

## R06 terminal metrics / R07 literal-modulus emitter — 2026-12-09

R06 exact 4126f9c8fb6d6a4f5abc217bc62f96e8c48c8ee2 run 48269781318 raw benchmark jobs 148184674673 (Clang),148184674851 (GCC): 23 rows each, frozen compile 15/15, body/native/Python 0/15. Diagnostic exponent 9223372032559808513: Clang V117 3531 -> V123 527 ns, fastest rival 2294 ns; GCC 4649 -> 812 ns, fastest 3536 ns. Diagnostic exponent 3689348814741910323 regresses Clang 3338 ->3563, GCC 4378 ->4679 ns. No promotion or ledger credit. Floor 48269781221 and GF2 48269781253 still active at decision.

V124 literal modulo 3/5/6/7/9/10 exact IR matcher added, shares guarded phase-block cycle engine using scratch RDI for modulus and compile-time reciprocal for fallback/tail. No change for unselected constant moduli, disabled modes or legacy flags. Expanded native test with 576 short/wrap/guard literal checks and 192 huge independent oracle checks, plus 8 literal fallback byte comparisons. Emitter pending hosted execution; no native PASS or speed claim. No new PR while #298 active, no duplicate CI. Frozen ledger unchanged.

## R08 independent characteristic-polynomial recurrence model — 2026-12-09

R07 preparation exact 29f3a07ca1ba8abd5e4105731048fd01cad4b2c3; previous #298 Floor 48269781221 still active, other seven terminal SUCCESS. No new CI. Added test_cayley_recurrence_model.js. For coupled_compact, sequential source updates give A=[[3,1],[3,6]], bias=[7,7]. Exact fixed point (-4,1) in Z/(2^64), translated linear map A, trace=9 determinant=15. For fib_compact A=[[1,1],[1,0]], trace=1 det=-1, temporary c preserved for zero iterations and c=b after positive trips. Cayley-Hamilton: A^k=uA+vI; pair product (tr*ac+ad+bc,bd-det*ac); specialized square (tr*a^2+2ab,b^2-det*a^2). Binary power pair instead of full 3x3 matrices, independent arbitrary precision masked 3x3 oracle plus literal sequential recurrence. Actual JS model 8192 direct, 2048 full-width oracle, 2048 split, 384 exponent edges, 4096 square equivalence = 16768 PASS. No native or performance claim; existing V101 runtime2 and fib fast doubling are strong baselines, operation count of generic matrix comparison is not a timing result. R08 OPEN. Other R08 families preserved. Frozen ledger unchanged.

## R08 native left-to-right characteristic recurrence — 2026-12-09

Added cayley_recurrence.c. Left-to-right exponentiation starts from A (positive trips), squares the coefficient pair, and for a set bit multiplies by A via (tr*u+v,-det*u), avoiding a general coefficient-pair multiplication. Unsigned u64 wrap exact, original affine fixed point and Fibonacci live temporary preserved. Local GCC 14.2 and Clang 17 each -std=c17 -O2 -Wall -Wextra -Werror -pedantic -fsanitize=undefined, actual output R08_CAYLEY_NATIVE direct=16384 wide=8192 split=8192 edges=386 PASS, 33154 checks each, 66308 total. Tested source blob cc8374167dd4095cc85145a2020235ff4534044d. Independent literal sequential and 3x3 matrix oracle. No FIRIN emitter integration or frozen timing. V101 and existing fib fast doubling remain untouched. No new PR or repeat CI while #298 active. Frozen ledger 292/2700 unchanged.

## R07 activation / R08 exact native emitter preparation — 2026-12-09

#298 all eight workflows terminal SUCCESS, R07 exact 29f3a07ca1ba8abd5e4105731048fd01cad4b2c3 opened draft #299 once, no repeat. R08 native standalone proof already committed f58b92266d4c00ec103c1fb98612616676bca4ac; source blob cc8374167dd4095cc85145a2020235ff4534044d readback matches recorded proof. Added --cayley-v125 opt-in in existing verified matrix selector, limited to exact fib shape or coupled matrix [[3,1,7],[3,6,7],[0,0,1]], small <=8 original direct path, descending exponent mask with two-coefficient squaring and fixed-bit multiplication, fixed point translation and simultaneous settlement. Preserve fib aliases and all unsupported paths, site counter after budget acceptance. Added full-live-output native test with independent 3x3 oracle, full-width trip counts, zero trips, old baseline and negative shape byte equality. Emitter not executed; no native PASS or timing claim. #299 active, no new PR or CI. Frozen ledger 292/2700 unchanged.

## R07 inherited build correction / R08 frozen recurrence gate — 2026-12-09

R07 #299 original exact failed C17 compile due to undeclared v89_skip; fixed at 881252da9e31f6d0481209717cfcefcd90b22809. Mirrored identical one-line E9 rel32 correction into R08 research branch to prevent inherited failure. No claim of native correctness from source edit. Added all nine R08 original frozen families (fib/coupled/affine four/register/repeated/invariant), 27 measured rows per bootstrap, 101/31/101/5 original samples and all five rivals. Independent literal Python wrapping recurrence checksum for every input, frozen eight source pins and raw report verifier retained; unselected seven families are measured as controls, not omitted. Native prerequisite, no new PR while R07 reruns, no duplicate CI, no ledger credit.

## R08 branch reconciliation — 2026-12-09

Draft #300 had mergeable=false and no visible exact workflow runs; common ancestor 29f3a07ca1ba8abd5e4105731048fd01cad4b2c3, R07 base 881252da9e31f6d0481209717cfcefcd90b22809. Both branches appended to the same recovery ledger EOF, while compiler correction already identical. Preserve all R08 history as a separate section before the final R07 frozen gate and copy R07 compile correction verbatim at its original EOF. No merge or force push. Reconciliation only; native verification pending.

## R07 frozen modulo benchmark gate — 2026-12-09

Eight frozen V110 reference/fixture/measurement blobs independently matched V117 exact cae583b7216b4210c0716eecb9272040c42815c2. Added 12 original modulo families, 36 scored inputs per bootstrap, 101 body/31 Python wall/101 native launch/5 compile samples, all five independent original rivals and V117 profile. All frozen inputs reconstructed by original generator, checksums independently recomputed via wrapping Python integer arithmetic and compared to no-opt and all executable outputs. Raw median and per-rival 5x gates verified after report readback; unsupported divisors retained in the benchmark. Compile counts per family, runtime counts per input. Native correctness prerequisite; GCC/Clang hosted execution pending. Floor 48269781221 active at start, no repeat, no performance claims or ledger credit.

## R07 hosted compile failure correction — 2026-12-09

#299 exact 29f3a07ca1ba8abd5e4105731048fd01cad4b2c3: seven workflows terminal failure, general CI SUCCESS. Raw V124 native jobs 148194420628/148194420919 and R01 jobs 148194420749/148194421085 independently show same C17 -Werror undeclared v89_skip at line 3629 and later static conflicting declaration. Standalone R07_MODULO_NATIVE direct=66048 huge=257 split=257 edges=1802 PASS per bootstrap. No emitted native or benchmark result. Replaced the premature helper call with identical E9 rel32 emission using already available emit/imm/patch_near; no other semantics, guard or test change. New exact verification required, no repeat on failed SHA. Frozen ledger unchanged.

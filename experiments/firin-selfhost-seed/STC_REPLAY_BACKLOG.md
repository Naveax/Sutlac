# STC-first historical experiment replay

Scope: historical first-party algorithm experiments, including rejected candidates. Keep independent Python oracle, C/C++/Rust competitors, ABI/ISA probes and historical benchmark inputs unchanged. A portable STC algorithm replay is not evidence that an optional native ISA path has been ported. Record exact source, native executable, oracle corpus and performance separately. Do not mark historical experiments replayed merely because a later algorithm is equivalent.

| Order | Historical slice | Algorithm family | Replay state |
|---|---|---|---|
| 1 | S209 | Sequential/fused polynomial, 3/4-bit windows, unroll, PCLMUL Barrett | Four pure STC sources and multiply source HOSTED PASS (S213 run49314814945); original 3321 rows and 8192 products replayed on both compilers. S214 hardware and forced fallback HOSTED PASS (49315924633); no promotion, CPUID overhead suspected; 0/30 hardware wins |
| 2 | S208 | Compact coefficient windows, sparse skip | S213 coefficient and op52 HOSTED PASS; S215 all four portable window sources plus op52, original corpus HOSTED PASS 2/2 (49318298198), 17280 native ordinary/clock oracles; exact assembly page geometry not claimed |
| 3 | S207 | GFNI matrix | S216 corrected HOSTED PASS (49319111636): matrix and affine scalar original map/run inputs; hardware GFNI lowering OPEN |
| 4 | S206/S205 | Scalar matrix and cold ELF layout | S216 table generation HOSTED PASS (49319111636); exact S206 cold ELF layout and original n/i corpus replay OPEN |
| 5 | S204/S203/S202/S200 | Table maps, compact geometry, SWAR, sparse dispatch | S217 corrected HOSTED PASS (49319111636): four exact table hashes, Tab24/44/Compact34 runtime original corpora, S229 opt-in enlarged arena boundary tests reached OOB exit76; incorrect expected65 harness failed, S232 correction HOSTED PASS 2/2 run49350877480; SWAR/guard/layout remain open |
| 6 | S201 | Near-power XOR | S218 corrected HOSTED PASS (49319111636): STC near-power + generic wide floor fallback, original rows/admission; S195 fallback performance not equivalent |
| 7 | S199 | Register polynomial windows and unroll | S227 HOSTED PASS (49349963806) four source-level windows and coefficients; S230 exact native opcode replay with STC-generated table HOSTED PASS (49350493198); standalone ABI open |
| 8 | S198/S197/S196/S195/S194 | Quick leaf, carry split, two-term XOR | S226 and S228 HOSTED PASS (49349963806), carry-split/quick STC and six exact native candidate paths; ABI separate |
| 9 | S193/S191/S190 | Native GF2 windows/masks/fusion | Existing STC sources; audit original exact tests before giving replay credit |
| 10 | S192 | Sparse SSE2 threshold variants | S228 HOSTED PASS (49349963806), exact wide/adaptive and original bounded/full-u64 corpora; ABI separate |
| 11 | S189/S188/S187 | Batch geometry, map compression | S224/S225 HOSTED PASS 49321673724 original map and batch corpora, array canaries and dispatch; portable scalar only, hardware/warm C ABI open |
| 12 | S185/S184/S183 | Hybrid GF2 polynomial/matrix | S222 S183/S185 original corpus HOSTED PASS (49320063643); S223 S184 cyclic basis/Barrett quotient/map and scalar polynomial original corpus HOSTED PASS (49320556170); hardware lowering OPEN |
| 13 | S181/S180/S179/S178 | Period, batch, floor-sum and SSE2 | S220 original 4096 S179 rows per mode HOSTED PASS; S221 pure STC S181 original 7680 rows HOSTED PASS (49320063643); S228 HOSTED PASS (49349963806) exact S178 SSE2 and S179 bounded + supplemental seed178 wide; S231 original seed179 wide replay HOSTED PASS (49350493198); S180/ABI open |
| 14 | S176/S175/S174/S173/S172/S170 | Vector reduction, prefix, cache, ISA policy | S233/S234 S174 native/portable hosted PASS; S240 S170/S172/S173/S176 exact STC ELF lanes prepared; hardware trace, state/ABI and frozen scores remain separate |
| 15 | Earlier V/S experiments | Full repository inventory | OPEN; enumerate exact sources before coverage claim |

Acceptance: each original algorithm gets a pure STC implementation where expressible; hardware-specific semantics additionally require STC lowering and independently verified execution on capable hardware plus safe fallback. Native executable must be self-host compiled, and original input/oracle coverage and frozen rival score must remain distinguishable. Never weaken gates or silently drop unsuccessful variants.

## Exact C-source inventory at S214

- `intern_reference.c` — blob `b1820599dba31f53de690fdef4df94c1ecea6fed`
- `launch_s171.c` — blob `bba4f87a5684d1ef55daab158d17b9a6b7733cfd`
- `s170_isa_gate_test.c` — blob `cadca193fcfd90d85a95faef13748061703ccf89`
- `s170_simd_probe.c` — blob `4cd4fcd02fbaa2bd15767a4d6b9c52c0776dbc2f`
- `s172_cache_abi.c` — blob `13764477b46fdbc1b8693335d4c742919671c78e`
- `s172_cache_probe.c` — blob `a8439636ece62914979e93c55936f7e8da544b27`
- `s173_work_abi.c` — blob `9ceac8f43201140a2ee0a4823f64434173e63bcc`
- `s173_work_probe.c` — blob `5065ea3ca0ff1871b6906b9c7c07825ee97c4e80`
- `s174_prefix_probe.c` — blob `1822a792e82d16311868c99ed0fcc110977618d4`
- `s175_multi.c` — blob `fa859b0c162def1a419a2dd9c604b94560aee724`
- `s176_compare.c` — blob `0bb5477bb82b273f6db8aba9702ca7e2e1c90e54`
- `s176_failclosed.c` — blob `2d77ab1f10e5d3dfbb940c90ab7a4bb885763ec3`
- `s178_sse2_probe.c` — blob `d54127482d1e74a3931955341bda013a4f9114c0`
- `s179_closed.c` — blob `0fa9373863647d4491a99644d9b522466721145d`
- `s179_floor.c` — blob `5f560cc4487b58f63beb9b991f3aece580c07802`
- `s180_batch.c` — blob `bf01e3a4a9d6c0c17698608ab7fb37db5e257a1b`
- `s181_period.c` — blob `44c353d3f5cb4438a34283c32eb009dcd64ba4fd`
- `s183_gf2.c` — blob `0073a369c6b9b6a7aabc4cc1f4fbccf9ca9a9fb9`
- `s184_poly.c` — blob `de4d7ac5c71235933a48811b88a060bb75296474`
- `s185_hybrid.c` — blob `d0d6e7e15f5290827a367fcbc6b19a6c7f9280d9`
- `s187_maps.c` — blob `57fe10aad8f45c7ba385f149c4d5f67b2d7f30d7`
- `s188_batch.c` — blob `3e0f674c6f4f01a96fc81079c7686ef0a4a1eae7`
- `s189_batch.c` — blob `229e6371290329cc97d7e84368e6483e2cc5d92e`
- `s192_sparse_probe.c` — blob `7d9efda21c7f57e54f23860ff6bf35b6b441dfe1`
- `s195_probe.c` — blob `f076348cd5b224ca824bf2c7a9b646c0147599a2`
- `s198_probe.c` — blob `70d6859d3b0f0a56bbd32843dd8fd694e1213166`
- `s199_probe.c` — blob `d6648b79f1457d9560f69173d50627050de9ed3f`
- `s200_probe.c` — blob `4fd1a86db191006b84dc8a170b475fbb60a4dc02`
- `s201_near.c` — blob `82311fbd628afe8fb694023f1c130700bf28bc7c`
- `s203_probe.c` — blob `170454141910675b9af546fdd175a048d764f431`
- `s207_gfni.c` — blob `2250de1dd92250be0c04b72d99dfe8f1b6540246`
- `s209_fuse.c` — blob `7d583bf6b2603a7d778593636276945fd07741d1`

Inventory does not mean replay acceptance; reference and ABI/ISA-only files are distinguished from algorithm implementations when closing each row. Broader repository inventory remains open.

## Parallel queue S240
Five independent replay lanes x GCC/Clang (10 jobs), no duplication of active S239. S170 direct block replay guarded by independent historical native CPUID/XGETBV probe and pinned affinity; S172/S173 replay uses owned initialized frame and immutable affinity; S176 multi-affinity fallback tested if at least two CPUs. GFNI lane adds guarded legacy row-affine instruction and SWAR scalar alternative; original AVX512 eight-row geometry remains open. Hardware branch trace and standalone ABI are not inferred from oracle PASS. S239 remains independent. Production NO-GO.

S240 hosted run49372944097: S170/S172/S173/S176 all8 jobs passed (native corpus/batch, S176 multi-affinity); GFNI GCC passed, Clang assembler option failed before candidate. S241 isolates failed Clang replay and two new cached GFNI jobs. Exact historical AVX512 GFNI geometry, state/ABI and full frozen scores remain OPEN.

S241 3/3 PASS run49373528615, Clang GFNI repair accepted; new cached gate on GFNI-capable AMD9V74 and forced fallback on AMD7763, multi-affinity deny both. S242 seven shards target missing V110 classical body coverage121 families; not full V117, not production.

S243: original S206 n/i corpus and nibble matrix generation/application (GCC/Clang), S180 original batch corpus through STC ELF (GCC). Pending; exact cold layout/shared ABI remain open.

S242 7/7 baseline census accepted, 121 classical families, 361 profiles, 0/361 fivefold; S244 targets worst 24 families with exact-family STC sources and independent oracle. Generic optimizer integration not yet accepted.

S244 7/7 native candidate PASS; 24 families, 72 profiles, 0/72 fivefold. S245 ten new lanes include recurrence, affine, identity, SSA and memory elimination; pending. Keep original sources unchanged.

S245 10/10 hosted PASS;49 candidates,147 profiles,12 fivefold scoped. S246 ten lanes prepared including two opt-in native IR passes and remaining six classical optimization areas; default compiler integration and full frozen coverage remain open.

S246 10/10 PASS, two native rewrite rules accepted scoped, 19 family candidates; default integration open. S247 opt-in native component CLI and exact V124 cycle historical replay in ten lanes pending.

S248 repairs only two failed S247 CLI lanes; packed lexer framing. No replay of successful modulo lanes.

S248 2/2 CLI repair PASS, S247 all eight modulo lanes accepted. S249 exact V125/V126/V127 original corpus and new native SSA rule in ten jobs pending; general default pipeline remains open.

S249 10/10 PASS; V125/V126/V127 original corpus scoped native acceptance. S250 V123/V128 exact original inputs and SSA CLI composition pending; first normalization mask only, independent original flags/standalone ABI remain open.

S250 10/10 native PASS V123/V128 scoped and SSA CLI composition. S251 new adaptive GF2, fused floor and cached PCLMUL candidates pending. Dynamic affinity/standalone ABI/default pipeline remain OPEN.

S251 10/10 PASS; scoped PCLMUL cache, fused floor and adaptive GF2. S252 fast exponent selection, fused normalization and actual frozen PCLMUL comparisons pending.

S252 10/10 PASS; fast select and divrem scoped, frozen cached PCLMUL 0/30 wins vs fastest rival. S253 memoization, table floor and lazy gate new candidates pending; no 5x claims.

S253 10/10 PASS, lazy/forced-scalar frozen still below target, both Intel. S254 four register-only candidates, eight correctness and two frozen rival jobs pending. No 5x/default promotion.

S254 10/10 PASS, AMD7763 frozen radix3/unroll4 geo0.940419 max2.5x, 0 fivefold. S255 whole-register four experimental candidates and eight correctness/two frozen jobs pending. Pure STC general lowering OPEN.

S255 10/10 PASS, AMD9V74 all four variants 30/30 wins, best geo1.719024 max4.704782. S256 independent fast entry/selector/mul2 combinations pending. Full target and pure-STC generic lowering OPEN.

S256 10/10 PASS; AMD9V74 best geo1.846408 all15 wins, AMD9V45 best geo1.317243 8/15 wins. S257 new exact native IR rule, reduction/application variants and same-run S256 control pending. No 5x/default promotion.

S257 10/10 PASS native exact GF2 rule and same-run RED2/APPLY2 evaluation. S258 isolated CLI, ABI canaries, pure STC lazy matrix table generation in ten jobs pending; default pipeline and frozen 5x target open.

S258 10/10 PASS; isolated GF2 CLI and scoped standalone ABI; lazy pure STC policy1 geo1.464832 cold. S259 committed pure-STC coefficient array/bitwise or two-bit reduction with same-run original tree/matrix and frozen rivals; pending, no default promotion.

S259 10/10 PASS; pure STC runtime array initialization loses all frozen profiles. S260 native STC immutable data emitter extension, isolated test lowering, eight batch/two frozen lanes pending. General frontend admission OPEN.

S260 10/10 PASS, native immutable data fixed point, AMD9V74 best frozen geo1.225724 vs Intel6975P-C 0.599088. S261 native conservative IR admission and CLI integration ten lanes pending. Full target/default OPEN.

S261 2/10 CLI PASS, 8 failed on invalid parser fixture. S262 repairs only failed eight, adds two native multi-array rule jobs. Multi-array CLI routing and frozen 5x OPEN.

S262 10/10 PASS 87600 oracle. S263 new 50-job queue policy; permutation pass, CLI, edge, pure STC GF2 nibble multiply and frozen rival tasks. See PARALLEL_WORK_POLICY.md. Pending.


S263 exact f3be27ac5a9d18e0994d198c26e281bb189167d3 run49501248560 50/50 SUCCESS. All ten frozen logs inspected, 30 measured profile observations across four CPU models; no fivefold for any candidate. Intel6975P-C r3-new geo0.617847 (18 observations,3 wins), AMD7763 r3-new geo0.822493 (6 observations,2 wins), AMD9V74 r4-new geo0.939628 (3 observations,1 win), Intel8573C r3-new geo0.732025 (3 observations,1 win). CPU coverage incomplete per model. S264 opt-in all-or-nothing interleaved literal initializer pass, CLI/negative and native pure-STC GF2 application unroll2/8 (both radices), same-run S263 controls. 25 distinct shards x GCC/Clang; hosted pending, no acceptance or default promotion. Production NO-GO.


S264 exact 5b01aeb7ce4d69acf74553fd218173f82a8fafe6 tree162c08be25e8673e227895e2e5d786bbbaef6a7c run49513398335 50/50 SUCCESS; 86394 oracle,894 negative,33330 raw (330 series) independently recomputed, zero statistics/ratio mismatches. Intel6975P-C r4-u2 geo0.591045 vs same-run r4-control0.553141; u8 regresses; AMD9V74 r3-u2 geo1.371008 scoped 3 observations. No fivefold. S265 25 classical frozen families x two seed compilers; pure STC unroll2/4, paired Fibonacci register recurrence, scalar array-cell elimination with explicit bound, original/s246 control and five unchanged rivals. Exact original corpus plus bounded wrapping controls; no generic optimizer or full historical closure claim. Hosted pending. Production NO-GO.


S265 exact c91622e635517fd7d474f5e18d2d33e531c775ce run49514162230: 48/50 SUCCESS; two Reuse4 failed parser65 on conditional exit76, no native acceptance for those. 37728 oracle,116352 raw across 144 profile observations independently recalculated, 0 statistic/ratio mismatches. Both unroll variants 10/144 wins, 0 fivefold; no promotion. S266 repairs only failed Reuse4 jobs using conditional one-cell dynamic OOB guard, and adds 24 independent changed-input native guarded IR rewrite lanes x GCC/Clang. Parameterized recurrence affine squaring for key0/high-bit (general multiplier, arbitrary-key fallback); zero-factor chain and zero-register proofs; full IR match and mutation rejection; exact original inputs plus wide independent oracle. New candidate benchmark, no replay of unchanged S265 candidates except required controls and failed jobs. Hosted pending. Production NO-GO.

# S269 generic straight-line algebra

S268 exact 9ee23be4084d09d5bb744db58a7bf8b32cfdc8f9 run49516396419 50/50 SUCCESS (20 repairs and 30 bank lanes); repair oracle 11760, wide oracle 152, runtime negative 204, rule fallback 2214; bank oracle 1920, fallback 7644, routes 64. 48480 raw / 480 series / 60 profiles independently recalculated, zero mismatches; guarded 19/60 wins, zero fivefold, max1.550980. No global promotion.

S269 expands S246 restricted validated straight-line grammar with pure adjacent-local cancellation, multiplication by zero where the discarded operand is a local read, neutral-left simplification, constant reassociation and modulo-u64 wrapping. No source/IR full-shape template required. Do not remove input reads, writes, or potentially trapping operations. Unsupported grammar remains byte-identical. 20 distinct randomized algebra shards x two seed compilers plus five frozen classical family comparisons x two compilers; old S246 pass and unchanged independent rivals serve as controls. Hosted pending; no 5x claim. General allocator and native single executable driver remain OPEN. Production NO-GO.

# S271 bounded native hash-consing and wide IR

S270 exact ff20863ead3a4ad0d7b4ee35346270eb76159e78 run49518069520 50/50 SUCCESS, 73720 generated +6336 frozen oracle=80056; 2660 negative, 760 generated program observations, IR 392960 ->261120 bytes. Frozen 12/12 incremental IR changes, 29088 raw/288 series/36 profiles, independent statistics mismatches 0; 11/36 wins, 0 fivefold, max1.615836. SSA DAG32 ELF5264->656, DAG8 1808->656. Rule ELF 489996e95ab136a1b271cc2f2ef272dd4719a5fb15e46f3b496cbaabf7f25d73.

S271 replaces repeated linear value lookup with exact-key open-addressed hashing (8192 slots, <=4094 value IDs), extends admitted raw IR 16384->65536 bytes, uses packed-word streaming and exact malformed/oversized passthrough, preserves partial tails. 20 changed-input generated shards x2 seed compilers, five frozen families x2 including previously oversized SSA DAG128 and seq128. Original and S270 controls; no default promotion or compile-time speed claim prior to measurement. Native general CFG SSA, register allocation and full historical closure remain OPEN. Production NO-GO.

# S272 mixed hash and opt-in pipeline

S271 exact 549e1d0899dbc48db95e52bd66574a6fd9d3ec67 run49518681606 50/50 SUCCESS; 15440 generated +5280 frozen oracle=20720; 1760 negative; 320 changed generated program observations, 160 wide; aggregate IR6021120->2918400 bytes. 24240 raw/240 series/30 profiles, independently recalculated zero mismatches; 9/30 wins, zero fivefold, max1.557185. Frozen DAG128 ELF19088->656, 6/10 incremental IR changes. Native rule ELF64e97819171a32bcac27ca99311412e143e1a4088076ba54b4b2f9748d371284. S271 compile-pass speed was not measured.

S272 new full-key mixed hash with odd probe stride; same-width linear lookup control, previous S271 probe control. Three passes must produce identical IR. Twenty independently seeded generated benchmark shards x two compilers, four sizes per lane, 31 retained samples per variant; cold optimizer process wall time including I/O, distinct from generated program body time. Boundary valid4094/4096 and malformed/oversized fallback. Five new opt-in driver validation scopes x two compilers: general values, wide frozen, immutable data route, GF2/even route, integrity and exclusive output. Driver retains shell orchestration and experimental assembly opcode separate from native STC optimizer; no default promotion or fully-native driver claim. No runtime benchmark speedup claim before evidence. Production NO-GO.

# S273 native shift/modulo value tracking

S272 exact f267749746f483836a32e4f30ea641043cb9ccd8 run49519458685 50/50 SUCCESS, 10280 pass oracle +540 CLI oracle=10820, 1600+16 negative, 14880 raw/480 series/160 pass profiles, independently recalculated zero mismatches. Cold optimizer geometric means linear/S271=1.05847955, S271/S272=0.99843399, collision mode S271/S272=1.02147102. No overall promotion; S271 chosen as next semantic control. CLI10/10 PASS, valuepass ELF e0fb257e514657cd8eb181b85158479f3f077b6d11396d1d70e1d211cbe44e2f. Timing is optimizer cold process not generated kernel speed.

S273 admits immediate left/right shifts (25/26) and modulo (24) in the restricted validated straight-line grammar; folds known constants and modulo1 only when safe, tracks shift identities, preserves input consumption and zero-divisor status75 including prior writes. Unknown/zero divisor expressions remain potentially trapping; reverse liveness conservatively retains any residual modulo. 20 independently seeded arithmetic shards x two compilers plus five frozen CFG fallback scopes x two compilers; no CFG lowering, no performance claim, no default promotion. Hosted pending. MANTI freeze, production NO-GO.

# Fırın research evidence — 2026-12-07

This is a point-in-time evidence ledger, not a release or proof of general-purpose performance. Source and native tests are on stacked draft PRs; main contains the legacy Rust Evolution prototype and documentation.

## Exact acceptance records

| Version | Exact source SHA | Hosted evidence | Observed result |
| --- | --- | --- | --- |
| V40 | `53a0a217f194ce99c7e337ea595c3bf28b802c13` | [47863531879](https://github.com/Naveax/Sutlac/actions/runs/47863531879) | 2 jobs PASS, 2,376 checks, 20/20 parity within 5% of best rival, 4,620 profile candidate builds; V39 compiler tested. |
| V41 | `f6721fd7ddf166f68f89dd506e9bc59bfc1d6f9d` | [47863992116](https://github.com/Naveax/Sutlac/actions/runs/47863992116) | 6 native + benchmark PASS. Xeon 6975P-C: 4,526 to 2,540 ns (SSE2 vs scalar). |
| Fivefold | `7773ce9becfe3feb0a523eed565c89b1574d61e8` | [47865082747](https://github.com/Naveax/Sutlac/actions/runs/47865082747) | 2 jobs PASS as evidence generation; 20/20 compile, 0/60 body, 0/60 process 5x; runtime NO-GO. |
| V42 | `39dcf384aa8b4c0fc1d17d9b3d1cc13400438f18` | [47865736655](https://github.com/Naveax/Sutlac/actions/runs/47865736655) | 6 native + benchmark PASS. EPYC 7763: scalar 5,030, SSE2 3,507, AVX2 1,984 ns. |
| V43 | `4c32a6865fc758193f458f7b9a4980da2d7dfd7e` | [47866265430](https://github.com/Naveax/Sutlac/actions/runs/47866265430) | 6 native + benchmark PASS. Xeon 6975P-C: scalar 4,513, SSE2 2,539, AVX2 1,380, AVX512F 923 ns. |
| V44 | `0c4e4bdba1f9f32cca1e2c6a2fd32882eee2dd37` | [47867627346](https://github.com/Naveax/Sutlac/actions/runs/47867627346) | 6 native + benchmark PASS; 3,936 threshold checks, 60 invalid rejections; 132 profiles; default selected on Xeon Platinum 8573C. |
| V45 rejected | `aabc210a7fc221ff24caf09e4012b69b1b3c9c36` | [47869134236](https://github.com/Naveax/Sutlac/actions/runs/47869134236) | 4/6 optimized native jobs failed inherited V32 ablation assertion; benchmark ran but 3/45/81 regressions; not accepted. |
| V45 repair | `9cb5ec388947fc57ecfae1cf6f5b7dcf96ee03c0` | [47869950282](https://github.com/Naveax/Sutlac/actions/runs/47869950282) | 6 native + benchmark PASS; general CI [47869950763](https://github.com/Naveax/Sutlac/actions/runs/47869950763) failed with cancelled macOS job; Ubuntu and Windows passed. |
| V46 | `ce08371e7b18bc21137bc6c880f0a218ef1c8687` | [47870256328](https://github.com/Naveax/Sutlac/actions/runs/47870256328) | 6 native + benchmark PASS; general CI [47870256098](https://github.com/Naveax/Sutlac/actions/runs/47870256098) SUCCESS. |

## V46 native correctness

All six native jobs reported 742 bounded cases, total 4,452 scenario checks across configurations; four optimized jobs additionally reported 257 huge-count cases each (1,028). The two no-opt jobs intentionally do not run huge counts. These are reported test scenarios, not distinct real-world programs; individual scenarios exercise multiple compiler modes. Inherited tests also passed. A finite suite is not formal verification of the whole compiler.

## V46 full measured ablation

AMD EPYC 9V74, 201 paired observations, raw body nanoseconds, 20,000 iterations. Exact run above. No overhead subtraction; TSC evidence also retained by CI. Disabled means only the V46 closed-progression pass is disabled.

| Workload | Enabled | Disabled |
| --- | ---: | ---: |
| Empty calibration | 331 | 331 |
| Array | 431 | 431 |
| Array state | 4,997 | 4,978 |
| Register | 11,247 | 11,247 |
| Constant | 16,685 | 16,685 |
| Constant call | 16,584 | 16,585 |
| Invariant | 16,804 | 16,795 |
| Repeated | 11,176 | 11,177 |
| Scheduled (general stride) | 1,392 | 1,382 |
| Super45 | 22,133 | 22,133 |
| Super81 | 22,264 | 22,253 |
| Dep0 | 331 | 331 |
| Dep1 | 11,537 | 11,527 |
| Dep2 | 11,477 | 11,467 |
| Dep4 | 11,788 | 11,807 |
| Dep8 | 11,948 | 11,888 |
| Scheduled zero | 361 | 1,482 |
| Scheduled one | 390 | 1,473 |
| Scheduled negative | 390 | 1,443 |
| Scheduled pow2 | 380 | 1,412 |
| Scheduled negpow2 | 380 | 1,432 |

V46 changes algorithmic complexity for exact matched stride zero / signed power-of-two progressions. The general stride path still iterates. The small enabled/disabled differences on unaffected workloads do not establish a stable regression or speedup.

## V45 repaired targeted ablation

AMD EPYC 9V74, 201 observations, same-host disabled vs enabled: dep0 8,482 → 341 ns; dep1 11,177 → 11,167; dep2 16,595 → 11,167; dep4 16,594 → 11,176; dep8 16,594 → 11,176. These are internal compiler ablations, not independent rival speedups.

## V40 independent comparison: second runner

AMD EPYC 9V74, Clang bootstrap, 101 body samples. Tuned Fırın vs fastest rival (ns): array 561/801; array_state 6,299/6,480; register 14,382/14,622; constant_call 21,351/21,602; constant 21,342/21,602; invariant 21,342/21,592; repeated 14,371/14,641; scheduled 5,678/7,722; super45 28,302/28,562; super81 28,302/28,563. Empty is calibration and not counted. First runner is in README. Results are limited to equivalent fixtures, same-host measurements, not representative of all language programs. C/C++/Rust reference implementations use hand-equivalent closed forms where applicable.

## Limits and next work

- 5x is a target, not current runtime achievement. Independent V46 rival acceptance has not been performed. The V41 strict gate measured three final sizes per nonempty workload on two Intel runners; offline profile training excluded from compile timing and reported separately.
- Direct ELF backend targets Linux x86-64. Legacy main CI on other OSes does not validate native Fırın there.
- Benchmarks measure selected bounded integer workloads. No general ownership/memory safety, standard library, thread safety, GPU, WASM, general-purpose application or production readiness claim.
- Next proposed research V47: improve bounded superoptimization with independently proven modular identities, retain V46 exact tests, and compare against baseline; then register allocation, memory/cache and expanded fivefold acceptance. These are pending tasks, not implemented features.

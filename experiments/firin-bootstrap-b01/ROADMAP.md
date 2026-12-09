# Self-hosting and unified CPU/GPU research

User-approved direction: SÜTLAÇ must build its own FIRIN compiler. GPU/OCAK
included again as of 2026-12-09; MANTI remains a separate read-only research reference. Do not modify MANTI, main, or the frozen V117
performance ledger. V128/V129/V130 remain on their existing research lanes.
B01 starts from e33cbd57bbe1148706eb1c00cd0e5e4a1c319b5c, not a production acceptance.

| Phase | Acceptance target |
|---|---|
| B01 | Dynamic source buffer; then bounded dynamic IR with audited index/overflow/fixup checks; local/function/array limits tracked separately |
| B02 | Allocator, arena, checked allocation and ownership semantics |
| B03 | Byte/string/slice and necessary integer/pointer operations |
| B04 | Records, tagged values and collections required by compiler |
| B05 | Explicit file I/O, Linux syscall boundary and error propagation |
| B06 | Modules and deterministic symbol resolution |
| B07 | Minimal PIRINC library for compiler |
| B08 | Lexer written in SUTLAC |
| B09 | Parser and semantic analysis written in SUTLAC |
| B10 | IR and verifier written in SUTLAC |
| B11 | x86-64 Linux ELF backend written in SUTLAC |
| B12 | Port verified optimizations with independent differential tests |
| B13 | Stage 0 builds Stage 1; Stage 1 builds Stage 2 |
| B14 | Stage 2 rebuilds Stage 3; deterministic binary equality plus behavior tests |
| B15 | Routine compilation independent of C; keep pinned recovery seed |

B01 source growth is proportional to input with a temporary 16 MiB policy
ceiling. The IR, code, stack, local, argument, array and function capacities
are unchanged. No claim of compiling a full compiler in SUTLAC yet.

Local source buffer: GCC and Clang normal plus ASan/UBSan, 45 checks each,
180 total. Includes failure injection, exact limit, NUL, EOF and read errors.
Integration script is pending exact hosted execution (full checkout unavailable
locally). Run from full checkout with GCC and Clang separately:
```sh
cc -std=c17 -Wall -Wextra -Werror -pedantic -O2 experiments/firin-bootstrap-b01/test_source_buffer.c -o /tmp/b01-test
/tmp/b01-test
CC=gcc python3 experiments/firin-bootstrap-b01/test_source_integration.py
CC=clang python3 experiments/firin-bootstrap-b01/test_source_integration.py
```
No CI dispatch while previous scoped queue remains active.

## B01.2 checked storage foundation (before IR expansion)

Added reusable checked element-capacity growth and rel32 bounds/overflow validation. Dynamic machine-code allocation retains the current 256 KiB policy and existing optimizer limits. All direct code fixups route through checked rel32, branch/call/I/O fixup bounds added. Local unit tests GCC/Clang normal and ASan/UBSan 8207 checks per run, 32828 total. Full compiler integration remains unexecuted. See FOUNDATION.md for invariants and IR migration constraints.

## B01.3 typed IR ownership

Parser now grows separate typed main/function buffers using checked reserve and index-based append. Seal only parsed bodies to the original IMAX workspace before legacy verification/optimization; unused function bodies no longer reserve static IR arrays. Explicit release after output. IMAX, SSA/CFG workspace, optimizer semantics and CMAX unchanged. Generated IR dependency inventory and parent differential gate (20 planned checks/bootstrap). Local isolated header test 8199 PASS each GCC/Clang normal and ASan/UBSan, 32796 total; full compiler integration pending. Actual local Git blobs: checked_buffer.h c3c469feaa95cf6a9bc26e03b0f9a364420f24d6, ir_storage.h ccecf0a92524d95cf95f413a7f5fd05e4a477013, test_ir_storage.c 004d6fe0c99cdcaa9cc9e7fcb77b2c3c6ec79791.

## B01.4a count-sized CFG workspaces

The verifier uses a count-sized zeroed reachability/queue workspace and a count-sized instruction boundary array. V96 constant propagation uses one zeroed typed slot per instruction plus sentinel, releases it on normal and fallback paths, and uses the actual count for queue capacity. SSA and other optimizer tables still retain IMAX. Local CFG header tests GCC/Clang normal and ASan/UBSan: 10008 checks each (40032 total), including 10000 deterministic random graphs per run against independent transitive closure and 203 cases with both reachable failure classes. Hashes cfg_workspace.h 9871ae9d63d3549337e45884aad337afb4d41fba, test_cfg_workspace.c 84e32c1fa26fce0727201fe0d4710e8399aec903. V96 and full native integration unexecuted; parent differential gate prepared 20 checks/bootstrap. No performance credit.

## B01.4b count-sized SSA diagnostic graph and liveness

SSA graph, reach/work queues, leader table, liveness use/predecessor/pressure tables now allocate per verified body and release on completion. Allocation failure releases partial workspace. Conservative capacity formulas retain zero sentinel, size_t and unsigned index bounds. Shared native optimizer value/interval/order tables remain fixed intentionally, as do IMAX and all performance criteria. Local sizing helper tests: GCC/Clang normal and ASan/UBSan 81930 each, 327720 total, not execution of SSA or native compiler. Git blob SHA ssa_workspace.h 980f363e00c7cf72ae8dc817d310b7ad1ff441f2, test_ssa_workspace.c 8cc96f152bf2a0fa724fc245463118a89f328ec0. Parent differential gate 25 planned cases per bootstrap, including exact stderr JSON and ELF equality; not executed. No acceptance or benchmark credit.

## B01.4c native workspace ownership

24 native per-instruction/value tables now allocated transactionally with actual ni+1 capacity; shared SSA value, allocation interval and order tables allocated per mutually exclusive diagnostic/native phase. Stable through speculative rebuild and rollback; released after generate. Native ID zero reserved; legacy IMAX/SSA_MAX policy and V95 synthetic namespace remain unchanged. Local allocation group helper test GCC/Clang normal and ASan/UBSan 8200 each, 32800 total. Exact local blobs workspace_group.h c3b24aaba031cef2aefd9045435481cd457d35c7 and test_workspace_group.c 249dd933bd25eda5d1dcd4f1fcc51e24c6237c92. Parent native integration (80 cases/compiler) prepared, not executed. No full compiler or speed claim.

## B01.4d1 dynamic inliner scratch

Removed three static IMAX-sized inliner arrays. Per-body scratch output capacity min(IMAX, count+INLINE_BUDGET); target/remap capacity count+1. Checked remap sentinel, branch/argument/output bounds and transactional publication; no change to original inlining budget. Actual local test of exact inline_workspace.h with reconstructed parent algorithm and independent interpreter: GCC/Clang normal and ASan/UBSan 1001 cases each, 4004 total (1000 seeded generated IR programs and exact 8192-instruction case). Git blobs inline_workspace.h 3af7e67e31f6ccf88aaa7b55ae950e818c375f7c, test_inline_workspace.c 163933c9f5ef71c4a23f38d0ba33acee0f1ccaef, workspace_group.h c3b24aaba031cef2aefd9045435481cd457d35c7. Full native integration unavailable locally (GitHub DNS failure); 20 parent cases/compiler prepared. Remaining legacy arrays and IMAX unchanged. V128 run 48287928421 native clang 148247454633 and gcc 148247455408 successful; benchmark jobs 148249753507/148249753892 active at inspection. No new performance acceptance.

## B01.4d2 legacy optimizer storage and OCAK return

11 legacy IR-indexed analysis arrays moved to per-body transactional storage with actual ni count. Remaining three static IMAX arrays: call/branch fixups and offsets. Local helper normal and ASan/UBSan GCC/Clang: 8205 each, 32820 checks total. Header blob 2c55fda74c06d273e1fd25143580b00fab177cdc, test 2306e1d416be14a80046755788b02be26dc91f17. Full integration unexecuted; 20 parent differential cases per bootstrap prepared. OCAK G01 SUTLAC GF(2) kernel added, reference models 612 vectors agree, native and GPU UNVERIFIED. See experiments/ocak-g01/ROADMAP.md. Existing frozen CPU ledger 292/2700 unchanged.

## B01.4d3 relocation storage and corrected compute scope

All three remaining fixed IMAX declaration arrays in firin_v116.c migrated: per-body branch records grow on demand; per-body offset table count+1 with unmapped sentinel; whole-executable call records grow and survive until final patch. Existing IMAX policy remains 8192. Explicit rejection of an unmapped target is a deliberate new fail-closed rule requiring native parity validation. Unit test and parent differential 34 cases/compiler prepared, NOT RUN. User clarified MANTI owns numerical execution; OCAK is interface preparation only, no GPU compiler, no MANTI port/compile/dispatch. See experiments/ocak-g01/ROADMAP.md. No compilation or new CI this turn. Historical test counts and frozen acceptance 292/2700 unchanged.

## B01.5 and self-host seed vertical slice

User narrows active work to SUTLAC alone; suspend OCAK/GPU/MANTI/provider work. Experimental FIRIN_IR_LIMIT compile-time range 8192..32768, original default and CMAX preserved; 11 boundary/byte-parity scenarios/compiler prepared. New SUTLAC-written exit-only source-to-ELF seed, interpreter-based actual ELF execution 87 cases PASS locally, exact blobs in experiments/firin-selfhost-seed/README.md. Actual FIRIN seed, extended IR native validation and all B02–B15 full gates remain open. Branch-scoped push workflow only, no PR creation or repeated dispatch. No performance credit.

## Hosted B01.5 acceptance (scoped)

Exact head 1aa07f84e162f47b79c29c32f4750d50fab7fdf3, run 48301930957, GCC job 148296223562 and Clang job 148296223860 both SUCCESS. Raw logs: each compiler 11 IR capacity checks, 24 source integrations, 34 fixup integrations, 87 interpreted ELF cases and 87 each of three native seed modes, 928 V116 paired inputs, 123 compiled, 60 byte equal. Both compilers explicitly log FULL_SELFHOST NOT_RUN. Nine helper suites normal and ASan/UBSan each; no new five-rival performance acceptance. Default 8192 and experimental 32768 confirmed in this scope.

## B01.6a function registry candidate

Dynamic checked function registry; function identities remain numeric and parser borrows a record only inside one definition. Post-parse template, IPA summary and call-closure tables allocated by actual function count (minimum one zeroed sentinel). New opt-in FIRIN_FUNCTION_LIMIT range 16..64; default 16, AMAX/VMAX/CMAX/IMAX defaults unchanged. Function capacity gate includes 90 builds, 396 real program executions, 6 negative cases per compiler; no execution claimed before exact CI. Full B01.6 remains open for variable/argument/array/frame constraints. GPU/OCAK/MANTI deferred. Frozen 292/2700 independent acceptance unchanged.

## B01.6a hosted acceptance (scoped)

Exact 4f804f26d1d9a4b62d7239fb37308a1308d023b4, run 48302610841 terminal SUCCESS. Raw GCC 148298592113 and Clang 148298592541 each 90 builds / 396 executions / 6 rejects PASS, V116 928 paired inputs PASS, FULL_SELFHOST NOT_RUN. Opt-in 64 functions accepted in tested matrix. No new performance acceptance.

## B01.6b array storage candidate

Dynamic array registry and native per-identity memory/virtual tables. Default four arrays; opt-in 16, each 4096 elements; explicit total bound 16384 default or 65536 opt-in. The original code bounded each array, not all arrays together at 4096. No language-visible heap, no change to nine locals/four parameters. Native parity, bounds and disjointness gate prepared: 75 builds / 310 executions / 8 rejects per compiler, not yet run. Only SUTLAC active, MANTI/OCAK/GPU deferred. Ledger 292/2700 unchanged.

## B01.6b hosted acceptance

Exact a342b5a3e365d4cc6b9cd4d1ec0a273ea36f9a8e, run 48303334771 SUCCESS. GCC 148301136522 and Clang 148301136938 each report 75 builds / 310 executions / 8 rejects PASS; 928 V116 paired inputs PASS; FULL_SELFHOST NOT_RUN. No performance credit.

## B01.6c wide stack-local candidate

Opt-in FIRIN_LOCAL_LIMIT=31; default 9 unchanged. Isolated scalar stack emitter, explicit --no-opt only; logical locals separate from physical register bank, distinct main array and callee frames, checked calls and branches. Prepared 23 builds / 98 actual ELF executions / 4 rejects per compiler, not yet executed. No optimized wide path, general heap or expanded argument ABI. SUTLAC only, frozen 292/2700 unchanged.

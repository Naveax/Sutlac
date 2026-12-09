# CPU-only self-hosting lane

User-approved direction: SÜTLAÇ must build its own FIRIN compiler. GPU/OCAK
excluded; MANTI is separate. Do not modify MANTI, main, or the frozen V117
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

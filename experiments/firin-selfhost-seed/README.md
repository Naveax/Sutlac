# SUTLAC self-host seed: a narrow executable compiler slice

Scope: CPU SUTLAC only. GPU, OCAK, MANTI, external providers and wider
ecosystem expansion deferred. This is not the B15 finished compiler.

`seed_exit.stc` is written in the current SUTLAC native subset. It reads
a u64 byte count followed by one little-endian u64 per source byte.
It accepts exactly ASCII `exit <decimal-u64>\n` (1..20 digits),
checks grammar and overflow before output, and emits a 192-byte x86-64
ELF with a fixed RX segment, non-executable stack and an exit syscall.
It returns 65 for malformed source, 74 for a truncated binary stream.
It accepts leading zeroes within the 20-digit policy. Output is not a
compiler executable; it is the executable for the input exit program.

Independent Python subset interpreter executes the actual seed source;
Linux executes the resulting ELF bytes. 87 local cases PASS, including
73 valid source inputs and 14 negative cases; deterministic output
rechecked on each valid case. Source blob
45d45bf74e76f06727cb40e5151c101310ec0c8c, oracle/test blob
3a06b21a8bc91ca8c01558f57ff26a8f70597a2e. Actual FIRIN-compiled seed
and full native candidate NOT_RUN locally; checkout blocked by DNS.
The scoped hosted gate builds both GCC and Clang, then runs all seed
vectors on three FIRIN modes. No self-host cycle or speed claim.

| Phase | Current evidence and next acceptance |
|---|---|
| B01.5 | 32768 opt-in build policy source + 11 native checks/compiler prepared. Default stays 8192. |
| B01.6 | OPEN: local register/frame and function/array capacity coupled; no blanket increase. |
| B02 | OPEN: language-visible allocation, ownership, failure and release. Existing C workspace helpers are not a SUTLAC allocator. |
| B03 | OPEN: pointer, byte/string/slice and signed semantics. |
| B04 | OPEN: records, tags and collections required by compiler. |
| B05 | OPEN: general file I/O, OS interface, diagnostics; seed uses bounded binary stdin/stdout only. |
| B06 | OPEN: modules and deterministic symbol resolution. |
| B07 | OPEN: minimal standard library. |
| B08 | Partial seed: ASCII token recognition for exit/literal only. |
| B09 | Partial seed: exact exit-statement grammar and decimal overflow. |
| B10 | OPEN: typed IR and general semantic verifier in SUTLAC. |
| B11 | Partial seed: actual ELF header and exit instruction emission from source value. |
| B12 | OPEN: port verified native optimizations. |
| B13 | OPEN: full SUTLAC compiler capable of compiling its own source. |
| B14 | OPEN: independent Stage2/Stage3 binary equality, behavior and adversarial tests. |
| B15 | OPEN: daily independent compiler and frozen five-rival acceptance 2700/2700. |

Full release requires all of the above, not just a seed compiler or green
CI. No change to frozen performance ledger 292/2700. Keep C17 recovery seed.

## Hosted B01.5 acceptance (scoped)

Exact head 1aa07f84e162f47b79c29c32f4750d50fab7fdf3, run 48301930957, GCC job 148296223562 and Clang job 148296223860 both SUCCESS. Raw logs: each compiler 11 IR capacity checks, 24 source integrations, 34 fixup integrations, 87 interpreted ELF cases and 87 each of three native seed modes, 928 V116 paired inputs, 123 compiled, 60 byte equal. Both compilers explicitly log FULL_SELFHOST NOT_RUN. Nine helper suites normal and ASan/UBSan each; no new five-rival performance acceptance. Default 8192 and experimental 32768 confirmed in this scope.

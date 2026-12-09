# B02/B08/B09 independent bootstrap slices

Base: 73b143a12e7b6df4bfb8fbf32dea9e7b3b589a1f.
B01.6c run 48304795452, Clang job 148306235819 and GCC job 148306236417:
each 23 builds, 98 ELF runs, 4 rejects; each V116 928 paired inputs PASS.
Only the explicit scalar wide-local path is accepted. B01.6d optimizer OPEN.

This branch is intentionally isolated from the hourly development branch.
SUTLAC only; no GPU, OCAK, MANTI, main or frozen benchmark modifications.

- B02 arena_offset.stc: real SUTLAC arithmetic for bounded arena reservation.
  Four u64 input words (used, size, alignment, capacity); one output offset
  or UINT64_MAX sentinel. Arbitrary alignment 1..4096; zero size rejected;
  capacity < UINT64_MAX; no arithmetic wrap in range/size checks. This is
  offset calculation, NOT language heap, actual allocation, ownership,
  release, lifetime, memory safety or OOM injection.
- B03 checked decimal token value and byte-range boundary in lexer.
  No signed, pointer, slice or string type implementation.
- B08 lexer_ascii.stc: length + one u64 per byte, max 4096 bytes; each
  token is four u64 words (kind, byte offset, byte length, value).
  1 identifier (first four ASCII bytes big endian, not a symbol identity),
  2 unsigned decimal (checked u64), 3 single-character punctuation
  (ASCII value), 0 EOF (source length, zero length/value). Whitespace
  skipped; keywords remain identifiers; operators are single-character
  tokens and composite operators are not yet recognized. Numeric suffix
  and overflow fail closed. Status 65 invalid; 74 truncated input.
  Output is a streaming provisional token sequence: consumers MUST check
  process exit zero and the EOF record before use. Partial invalid output
  must never be published as an accepted token stream.
- B09 parse_exit_tokens.stc: consumes an EOF-framed successful lexer output
  of exactly the bounded exit/decimal production; outputs one u64 value.
  Only exact four-byte exit spelling; source spans and EOF checked.
  Caller must supply exactly one framed stream from successful lexer;
  trailing bytes beyond EOF are not checked by this slice.
  No full parser, AST, semantic analysis, or emitter integration claimed.
- B05 uses existing binary stdin/stdout; no file I/O added.
- B10/B11/B12 and B13-B15 remain OPEN. Existing seed stays unchanged.

Hosted gate: compile all three SUTLAC sources in scalar, optimized and
adaptive modes using both GCC and Clang Stage0; compare native programs
against independent Python integer and regex oracles. Do not claim
PASS until exact hosted log returns. No independent performance credit.
Frozen ledger 292/2700; production NO-GO.

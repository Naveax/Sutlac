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

## Hosted acceptance for first slice

Exact f2417c731009f9a10ac1851b795c4743e42998be, run 48306651724,
GCC 148312676798 and Clang 148312677300: scalar, optimized, adaptive each
182 lexer / 117 parser / 810 arena-offset checks PASS (6654 cases total).
No full heap, self-host or frozen performance claim.

## B03/B07 and B10 second slice

checked_range.stc returns 1 iff offset+length <= capacity, checked via
subtraction; zero length at capacity valid. This is a range predicate,
not actual slice or pointer implementation.

verify_typed_stack.stc accepts a count (1..4096), then pairs of u64
(opcode, operand). 1 push u64; 2 push bool (0 or 1); 3 add u64;
4 eq u64 producing bool; 5 drop; 6 return u64; 7 return bool.
Nonliteral operands must be zero. Exactly one terminal return, matching
single typed value; invalid opcode, stack depth/type or trailing opcode
rejects with 65, short read 74. Outputs peak abstract stack depth on
success only. External framing must supply exactly the declared records.
This is a typed straight-line stack IR subset; no CFG/SSA/effect/alias,
general verifier, or pointer support.

The second native gate compares against an independent Python stack
oracle and unbounded arithmetic; includes boundary, malformed and
deterministic random inputs. Diagnostic 4096-op subprocess and compiler
timings preserve raw samples and median/P95/P99/MAD; not comparable
to frozen benchmark rows or independent rivals. No fivefold credit.

## Third slice: B01.6d / B06 / B11 candidates

B01.6d opt-in --wide-reg-cache (FIRIN_LOCAL_LIMIT > 9 only) selects
up to four distinct locals by whole-body static reference count and maps
them to r12..r15. Other locals retain isolated spill homes. Callees save
and restore only registers they assign; new callee frames align rsp before
nested calls. Legacy optimization remains disabled. No slot reuse or
CFG liveness allocation claim. --no-opt retains the original scalar path.
Default nine-local build rejects the new option.

B06 symbol_lookup.stc: exact byte-key lookup (1..64 bytes, up to 4096
records), returns index or UINT64_MAX, rejects duplicate matching keys.
Not a complete namespace, symbol insertion, hash map or module system.

B11 emit_binary_exit.stc: input opcode and two u64 constants; emits
224-byte Linux x86-64 ELF with actual ADD/SUB/XOR/IMUL instruction,
followed by exit syscall. Invalid opcode rejects before output. The
executable's exit code observes only low eight bits; full arithmetic
and general codegen remain open. Independent test checks operands,
instruction bytes, ELF headers, NX stack, execution and determinism.
External framing and file publication still supplied by test harness.
No 5x acceptance or full selfhost claim.

Third slice hosted acceptance: exact 948a47024a6bab8820a3a2cedb73197ac7d62cdb,
run 48308115749 SUCCESS both GCC and Clang. Per compiler 32 builds,
271 wide-cache differential cases, 3 policy rejects; each of three
modes 172 symbol and 280 emitted ELF checks. Old scalar 23 builds,
98 executions, 4 rejects each. Code size 1422 -> 1312 bytes on the
selected nested call fixture; process medians mixed, no speed claim.

## Fourth slice candidates (B04/B11/B12)

record_layout.stc computes up to 64 field offsets with power-of-two
alignment 1..4096 and checked maximum record size 2^32-1. Publishes
offsets, final padded size and alignment only after successful input
validation. No record grammar, memory access or ownership implementation.

xor_interval.stc computes exact inclusive XOR across arbitrary u64
interval using four-case prefix parity and constant work; invalid reversed
interval rejected. Independent per-bit arbitrary-precision oracle and
bounded brute force; not a port of the whole V116 optimizer nor frozen credit.

emit_binary_write.stc emits a 264-byte x86-64 ELF with real arithmetic
instructions, then writes the entire u64 result to stdout using Linux
write and exits 74 on non-eight-byte return. Tests include closed stdout.
No general codegen, compiler self-reproduction or native file writer.

Fourth slice accepted: 504e8934b2f08b883e3db11ef79268ec7e83139d,
run 48308629072 both compilers SUCCESS. Each of 3 modes 616 layout,
811 XOR and 344 full-width ELF checks. No full record grammar,
optimizer port, self-hosting or fivefold acceptance.

## Fifth slice: CFG liveness and source-to-ELF

B01.6d --wide-live-alloc opt-in on 31-local build: checked predecessor
worklist, per-instruction live-in/live-out masks, conservative interference
cliques including dead stores and parameter prologue. Graph coloring maps
noninterfering locals to shared r12..r15 or shared stack slots. Callee
register custody and frame alignment from wide-cache retained. Old scalar
and wide-cache options unchanged. Not general SSA allocation or legacy
optimizer admission. Independent path-walk oracle, randomized CFGs,
native loops/calls/diamonds and actual frame-size checks.
B08/B09/B11 compile_arithmetic_source.stc accepts exact ASCII grammar
write64 <decimal-u64><+|-|^|*><decimal-u64> newline exit 0 newline,
bounded to 4096 source bytes. Source transported as count + u64 per byte.
Checks entire grammar and overflow before publishing ELF, uses real
arithmetic instructions and full 64-bit result via checked Linux write.
One SUTLAC program implements recognition, parsing and native emission;
external Python only supplies framing and independent verification.
Still not general lexer/AST/typed-IR integration, filesystem compiler,
or self-host cycle. Full optimizer and independent 5x ledger unchanged.

Fifth slice accepted: exact a4ef69c21149194f34cae53609b4ee33df6b21b3,
run 48314130809 SUCCESS both compilers. Each compiler: 1500 graph
oracle + 6 invalid cases in normal and ASan/UBSan; 129 builds and 313
three-mode differential cases both normal and sanitized compiler.
Each of three source compiler modes: 266 valid and 111 rejects.
Selected reuse frame 816 -> 560 bytes, ELF 4445 -> 3887 bytes
(scalar to live). No timing claim or full self-host acceptance.

## Sixth slice candidates

B02 arena_handles.stc is a fixed 64-u64-cell arena with explicit
allocate/free/read/write, generation-tagged handles, stale and double-free
rejection, zeroing on allocation and release, bounded exhaustion and
retirement before generation overflow. Streams use explicit framing.
Status 0 success, 1 invalid handle, 2 exhaustion, 65 malformed request,
74 short read. Prior successful operation outputs may exist before a
malformed stream; this is not transactional stream publication.
It is actual bounded storage, not a dynamic heap, variable-size allocator,
pointer type, static ownership checker or general lifetime system.

B12 gf2_carryless128.stc computes the full two-word polynomial product
of two u64 values over GF(2). Independent coefficient-convolution
oracle. Shifts retain existing scalar fallback; mode coverage does not
imply optimized GF2 codegen or a full optimizer port.

Same-host live allocation diagnostic: 100000 loop iterations, 28
dependent updates per iteration, independent affine oracle, randomized
mode order, 31 runtime and 9 compile samples per mode. Raw samples
and median/P95/P99/MAD recorded with compiler/host/SHA. Not the frozen
independent five-rival benchmark. No performance acceptance credit.

Sixth slice accepted: exact a206a79ac6ab2671ea29a2899cb2fa35fc597cdf,
run 48314668047 GCC and Clang SUCCESS. Each compiler/mode: 35 arena
streams, 8271 operations, 9 rejects, 300 GF2 cases. Full heap and
optimizer port remain unaccepted. Diagnostic binary 2375 -> 1455
bytes; no meaningful process speedup established on the two hosts.

## Seventh slice candidates

B01.6e FIRIN_ARGUMENT_LIMIT=4..16, default 4. Greater than four
requires wide locals and sufficient local capacity. Shared outgoing
region begins at 528; FRAME ends after AMAX eight-byte argument slots.
Expression spills, saved scratch, syscall buffer, arrays and local
slots remain disjoint. Private ABI only, not public SysV interoperability.
Legacy optimizer remains unavailable in wide mode. Exact typed arguments,
nested spilled calls, array custody, invalid arity and normal/sanitized
compiler gates required.

B02 arena_blocks.stc: 256 u64 cells, 64 descriptor slots, deterministic
first-fit variable-size blocks with cell alignment 1..256. Allocation
request (1,size,alignment,0); free (2,handle,0,0); read
(3,handle,offset,0); write (4,handle,offset,value). Response status and
result per operation. Status 0 success, 1 invalid handle or offset,
2 exhaustion/fragmentation, 65 malformed command, 74 short read.
Generation tags and retirement guard prevent ABA from generation wrap.
Data zeroed on release and allocation. Explicit framing; no transaction
rollback across commands. Independent interval oracle (no shared bitmap).
This remains a fixed-capacity arena, not OS heap or static ownership.
Frozen five-rival acceptance unchanged.

Seventh slice accepted: exact 163f270c64a5fc9214cf734735fee9357b8449ba,
run 48315490003 both GCC/Clang SUCCESS. Normal and sanitized compiler
each: 36 ABI builds, 474 cases, 5 rejects; each wide mode 53 arena
streams, 11861 operations, 12 rejects. Compile-time invalid ABI build
guard also passed. No general heap or static ownership acceptance.

## Eighth slice candidate: expression pipeline

Actual SUTLAC programs form lexer_ascii.stc -> parse_expression_tokens.stc
-> emit_postfix_elf.stc -> native Linux ELF. Lexer output is framed by
EOF, parser receives successful token stream only and emits count plus
(opcode,operand) pairs. Grammar supports unsigned decimal u64, grouping,
left-associative +,-,*,^ (precedence * then +/- then ^); no unary, division,
variables, calls or statements yet. Checked source positions and bounds.
Emitter independently verifies stack depth and opcodes before publication,
emits actual mov/push/pop/arithmetic instructions and a checked stdout
write. Framing/launching files remain external. Independent Python AST
oracle and malformed/boundary tests. Not general compiler self-hosting.

Eighth slice accepted: exact 4dc752103b10388b5c3d2ba8c8387e1972d8c3dd,
run 48315998547 GCC/Clang SUCCESS, normal and sanitized compiler,
three wide modes each 230 native expression programs and 33 rejects.

## Ninth slice candidates: borrowed descriptors and runtime expression inputs

FIRIN_BORROWED_FD=1 requires wide locals. read64fd(N) and
write64fd N, expr accept literal 3..1023, main only. READ/WRITE carry
an explicitly verified descriptor operand (0 retains old stdin/stdout
semantics). Native Linux syscall uses borrowed fd and exact eight bytes;
short read/write and syscall failure exit 74 (subject to Linux signal
semantics, e.g. SIGPIPE). Existing scratch preservation retained.
Disabled build retains old syntax and identifier behavior. Caller owns
descriptor lifetime, offset and access rights. No implicit open, close,
seek, path handling or transactional output. Not full file API.

parse_input_expression.stc extends the previous expression parser with
single ASCII lowercase identifiers a..z as read-only runtime bindings.
Postfix opcode 6 carries slot 0..25. emit_input_expression.stc verifies
all ops/operands and stack height before publishing native ELF.
Prologue reads dense slots a through highest referenced name, once each,
from stdin as u64 words, before computation; missing/short input exits
74. Native loads use a disjoint 208-byte frame. Repeated references
reuse the same runtime value. No declarations, mutation, arbitrary
identifier length, calls or general compiler self-host cycle yet.
Independent AST oracle, file offset and wrong access tests, normal and
sanitized compiler matrices required. Frozen acceptance unchanged.

Ninth slice accepted: exact dc857c42807a99432e979e5480222bcb207e6c92,
run 48317547493 GCC/Clang SUCCESS normal and sanitized compiler.
Per compiler matrix configuration: 139 fd native cases, 10 rejects;
each of three wide modes 110 expression programs, 440 native cases,
216 rejects. General path I/O, declarations and full selfhost remain open.

## Tenth slice candidate: verified SUTLAC postfix constant folding

fold_postfix_constants.stc validates up to 4095 framed operations,
performs only pure u64 constant-subtree folds for ADD/SUB/MUL/XOR,
and preserves every runtime binding load and order. Rejects malformed
opcode/argument/stack before publishing output. No algebraic identity
elimination across variable loads, no division/traps, no reassociation.
Independent tree oracle, exact output IR, idempotence, before/after
native ELF execution and short-input equivalence. Reports aggregate
binary size diagnostic, not timing or frozen five-rival acceptance.

Tenth slice accepted: c008b9c05c4a8004e1efed5a5917f9934bf07e24,
run 48317888874 GCC/Clang SUCCESS. Each of three optimizer modes
and four compiler configurations: 168 programs, 504 native differential
cases, 9 rejects and 4095-op boundary. Aggregate ELF size 257120 ->
235392 bytes. No runtime speed or general optimizer claim.

## Eleventh slice candidate: straight-line SUTLAC program compiler

lexer_program.stc retains LF and exact packed ASCII identifiers of up to
8 bytes, rejecting longer names. parse_program.stc consumes a successful
lexer token stream and implements a declaration prefix (let), assignment
(set), input64, write64 and final exit with required LF. Up to 64 named
u64 locals, expression precedence and parentheses, wrapping +,-,*,^.
Names are matched exactly for valid lexer output. No self-reference or
use before declaration; no duplicate/reserved identifiers. Source limit
4096 bytes, maximum 4095 IR operations. Blank lines accepted.
emit_program.stc independently checks sequential declaration indices,
local initialization, statement stack depth, opcode/operand validity
and exactly one final exit before publishing ELF. Native rbp-relative
512-byte local area and separate expression stack, checked eight-byte
stdin/stdout syscalls. Partial runtime output before later failed read
is intentional. No control flow, calls, types beyond u64, general file
paths or full self-hosting. Old expression-only paths remain unchanged.

Eleventh slice accepted: 81d264ca2214a9a729860c65426faf67861c2618,
run 48318666454 GCC/Clang SUCCESS normal and sanitized compiler,
three wide modes each 88 native programs and 39 rejects.

## Twelfth slice candidate: structured control flow

parse_control_program.stc extends the straight-line source parser
with if/else/end and while/end, maximum nesting 64, unsigned u64
comparison (<, ==, !=) at condition level. Comparison operands are
arithmetic expressions with existing precedence. Composite comparison
tokens must be contiguous. No comparison as an arithmetic value,
no declaration inside control flow, no early exit, break or continue.
Branch targets are IR indices resolved at block close. The native
emitter independently verifies u64 operands, bool condition consumption,
linear empty stack at branch boundaries, declaration prefix exclusion,
target bounds, and final exit. Two-pass offset calculation emits actual
signed rel32 forward/backward jumps (bounded by the 4095-op program).
No CFG claim beyond this structured prefix and empty-stack invariant.
Native differential uses independent expected outputs and Stage0 on the
common source subset. The parser requires the explicit eight-array
experimental build; older capacity/grammar paths are preserved.
General functions, arrays in compiled source, ownership and full
self-hosting remain open. Frozen five-rival acceptance unchanged.

Twelfth slice accepted: exact 1ea2c0e642691782f78e9b1473d42d7297aae4c3,
run 48319573026 GCC/Clang SUCCESS normal and sanitized compiler.
Each of three wide modes: 111 native programs, 35 rejects.
Structured control flow scoped acceptance only.

## Thirteenth slice candidates

Nearest-loop break and continue added to structured parser. Block
records retain loop entry and chained break fixups; loop closure
patches all breaks to its first following IR instruction. Nested if
and while frames cannot redirect a break to the wrong loop. Outside
loop use and trailing tokens fail closed. Emitter remains unchanged.
New common-subset native and Stage0 differential cases.

Same-host control diagnostic compares Stage0 scalar, Stage0 live and
the native SUTLAC pipeline on a dependent 100000-iteration loop,
with independent Python result, randomized execution order, 31 process
samples and 9 compile samples per mode. Compilation wall includes
three prebuilt pipeline processes versus one Stage0 process. Raw
timings, exact SHA and host recorded; not frozen five-rival acceptance.

Thirteenth slice accepted: exact 9e1ccfdeae7d61d39631681e2905b3848a0a2685,
run 48320000603 GCC/Clang SUCCESS. Each wide mode and compiler
configuration: 116 native programs and 41 rejects. Diagnostic on
Xeon 6975P-C: Stage0 scalar/live/pipeline ELF 620/511/808 bytes;
GCC runtime medians 282908/267498/806643 ns; Clang
300173/281449/806925 ns. Pipeline slower at runtime, faster measured
compile wall (prebuilt stages). Not frozen performance acceptance.

## Fourteenth slice candidate: native function-module IR

emit_function_module.stc takes framed module: nf then nf function
bodies followed by main; each body starts argc, instruction count,
then opcode/operand pairs. Up to 64 earlier-defined functions,
16 immutable u64 parameters, 4095 total IR ops, 64 expression
stack words per body. Opcode 17 CALL earlier function ID, 18 RET;
1 constant, 2..5 arithmetic, 6 parameter load, 11 main input,
9 main output, 10 final main exit. Independently checks arity-derived
stack consumption, parameter bounds, forbidden function I/O,
acyclic call order, exact body termination and final stack depth.
Native private stack ABI saves rbp, reads caller args in reverse
stack order, returns rax; caller removes arguments and pushes result.
Actual rel32 calls and initial jump to main. No public ABI,
recursion, mutable function locals, source function parser,
or control-flow integration admitted by this slice.

Fourteenth slice accepted: 441acea427b6bc0741d0bf4064c875aac8795664,
run 48321961097 GCC/Clang SUCCESS normal and sanitized compiler.
Each of three wide modes: 96 modules, 288 native cases, 21 rejects.
Native private CALL/RET scoped acceptance, not source parser.

## Fifteenth slice candidate: source function module

parse_function_module.stc consumes lexer_program token framing.
Up to 64 earlier-defined named functions, 16 distinct immutable
u64 parameters, 8-byte exact ASCII identifiers, and a single return
expression per function. Main supports write64 and final exit;
input64 is main-only. Nested function calls use a bounded operator
stack with call markers and argument counts. Parameter reference
and function identity are distinct; duplicate parameters/functions,
wrong arity, unknown/forward/recursive calls, reserved identifiers,
and malformed separators are rejected. Emitted module format is
independently checked by the already accepted function emitter.
Eight-array experimental compiler build. No combined control-flow
and function parser, general mutable function locals, recursion,
full self-hosting or five-rival acceptance.

Fifteenth slice accepted: daf2f165ccd7fc593e32274a6dc26c1adb823629,
run 48322331714 GCC/Clang SUCCESS normal and sanitized compiler.
Each of three wide modes: 86 source modules, 258 native cases,
26 rejects. Source function slice acceptance only.

## Sixteenth slice candidate: combined native control modules

parse_control_module.stc combines the earlier source control and
function parsers without replacing either. Up to 64 functions,
16 immutable parameters and 64 total parameter/local names per body;
locals are initialized in the declaration prefix and mutable thereafter.
Each function has a single final return, main a single final exit.
Nested calls and loop/if/else/break/continue use prior semantics.
Call targets are earlier function IDs; branch operands are global
instruction indices but must remain within the current body.
emit_control_module.stc independently verifies local declaration
order, parameter immutability, stack depth, typed condition consumption,
same-body empty-stack branch targets beyond the declaration prefix,
arity, final return/exit and function I/O restrictions. Native frame
saves rbp, reserves 512 bytes for private locals, accesses immutable
caller arguments above rbp and restores frame on RET. Main has its own
frame. No public ABI, recursion, early returns, arrays in compiled
source, wider type system or full self-hosting yet. Source limit
4096 bytes; eight-array and 31-local Stage0 build required for parser.
Independent result oracle and common-subset Stage0 differential,
including 64-name boundary and cross-frame malformed IR.

Sixteenth slice accepted: exact 2fcb2a7b645227d126e10baf3c12e8c49cdd9d21,
run 48324300256 GCC/Clang SUCCESS normal and sanitized compiler.
Each of three wide modes: 99 native programs, 35 rejects.
Function/control integration and per-frame locals scoped acceptance.

## Seventeenth slice candidate: native peephole emitter

emit_control_module_peephole.stc is opt-in, keeping baseline emitter
and its independent module verification. Signed imm32 push only for
exactly sign-extendable u64 values; all other constants retain movabs.
ADD/SUB/XOR update the remaining top-of-stack directly after popping
right operand. MUL unchanged. Verified adjacent comparison and JZ
fused into cmp + inverse unsigned/equality rel32 conditional branch,
without materializing bool; comparison and JZ cannot be branch
targets because their incoming expression stack is nonempty.
Two-pass offsets account for shortened encoding. Identical integrated
source/negative corpus plus independent signed-immediate boundary and
unsigned comparison cross-product tests. Same-module diagnostic
benchmarks 100000 iterations, 31 process wall samples per emitter,
randomized order, exact host/SHA. No frozen acceptance claim.

Seventeenth slice accepted: exact 4a615423873286f82aabc01d936b1cf14030d3ce,
run 48324765799 GCC/Clang SUCCESS. Each of four compiler configurations:
baseline and peephole 99 native programs and 35 rejects per wide mode;
576 independent boundary differential cases. Xeon 6975P-C native loop
ELF 696 -> 616 bytes. Normal GCC median 724151 -> 594921 ns;
Clang 704957 -> 573735 ns. Same-module diagnostic only.

## Eighteenth slice candidates: global arrays and component bootstrap

parse_array_module.stc extends the combined control module parser;
main-only array declarations after function definitions and before
scalar declarations, exact ASCII names up to eight bytes, 16 arrays
of 1..4096 u64 elements, indexed loads/stores, nested indices and
function calls inside indices. Framing adds array count and lengths
before the existing module header. Opcodes 22 load (index consumed,
u64 produced), 23 store (index then value, both consumed). Arrays
cannot be named as scalar locals or function identifiers. No array
access in functions. emit_array_module.stc independently verifies
array metadata, operands and stack contract, and retains the
peephole and control-module checks. Main allocates zeroed anonymous
private Linux mmap with disjoint layout, checks syscall failure
(exit 71), then uses r12 base and unsigned index guard (exit 76).
No mmap for zero arrays, process exit reclaims mapping. Not general
heap ownership, dynamic arrays or production allocator.

test_component_bootstrap.py attempts an actual native lexer rebuild:
Stage0 builds the compiler components; SUTLAC pipeline compiles
lexer_program.stc to lexer1, then lexer1 tokenizes its own source
for the same parser/emitter to produce byte-identical lexer2.
Both rebuilt lexers compile checked_range, symbol_lookup and
parse_exit_tokens utilities with independent behavior oracles.
Parser/emitter remain Stage0-built, so this is component bootstrap,
NOT full Stage1 -> Stage2 -> Stage3 compiler self-hosting.
Explicit Stage0 wide 31 locals, 16 arrays and 32768 IR opt-in.

First eighteenth-slice gate: bbc89c8cbe871ff9128e045db9f2cc3dfebda4fa,
run 48325949650, both jobs FAILURE (sanitizer steps skipped).
Both normal compilers passed 91 array programs and 36 rejects in
each of three wide modes, and the scalar component bootstrap
passed 344 oracle cases and 9 lexer rejects with a repeated 3720-byte
lexer SHA256 c509f6f21a1684b4c081ea2935194693d7d1f184eaec177e3933bbe63620441d.
The second mode failed in test harness baseline creation because
checked_range0 already existed. Stage0 exclusive-create policy is
intentional and unchanged. Fix 5a9d4c8170770279af2a71781c55427f7350a695
makes utility output paths mode-specific. Full corrected matrix
required before scoped acceptance.

Current component-source compatibility audit: lexer_program 1360
bytes/742 tokens including EOF; parse_array_module 12501 bytes/5467
tokens, five identifiers longer than eight bytes; emit_array_module
6552 bytes/2647 tokens, one long identifier, eight modulo uses and
one shift builtin use. Source, token/IR capacity and exact identifier
handling, modulo and shifts must be addressed for compiler component
rebuilds. No full self-host claim.

Eighteenth slice accepted: exact 424f2cc65509e2d08c44396ed1d962aa57aaa864,
run 48326286351 GCC/Clang SUCCESS normal and sanitized compiler.
Each of three modes: 91 native array programs, 36 rejects; 344
component bootstrap oracle cases, 9 lexer rejects. Repeated lexer
3720 bytes and SHA256 c509f6f21a1684b4c081ea2935194693d7d1f184eaec177e3933bbe63620441d
in all configurations. Parser and emitter rebuilds NOT_RUN.

## Nineteenth slice candidate: expanded three-component bootstrap

FIRIN_ELEMENT_LIMIT defaults to 4096, experimental 8192 requires
wide locals. Old array and optimizer policy retained. New isolated
lexer_bootstrap accepts 16384 source bytes and 16-byte ASCII names.
Short identifier value encoding is unchanged; long identifiers use
a per-source intern ID with bit 63 set, assigned only after exact
equality of both packed eight-byte segments. No prefix or hash
collision. This token protocol requires a successful lexer and
cannot be used to compare identifiers across source streams.

parse_bootstrap_module and emit_bootstrap_module support 8192 token
capacity (including EOF), at most 8191 IR operations, 16 arrays of
1..8192 words, existing local/function/stack and control-flow
invariants. Modulo opcode 24 uses unsigned div with exit 75 on zero.
Literal shift opcodes 25/26 accept 0..63, main only, no dynamic count.
Parser validates complete literal shift syntax and emitter validates
opcode, body and operand independently. Native 64-bit shift matches
wrapping unsigned semantics. Existing parser/emitter remain unchanged.

test_full_bootstrap_slice.py compiles all three components with
Stage0, builds Stage2 from Stage1, builds Stage3 with Stage2, compares
all three Stage2/Stage3 binaries, tests valid sources against
independent Python lex/result oracles and verifies malformed IR/source
rejection. Candidate only until exact hosted results. Python still
orchestrates framed component processes. No complete historical
language, standalone integrated driver, generalized ownership,
production or independent frozen five-rival acceptance claim.

Nineteenth slice accepted: b9c8093a3485ff1f542f536fa62cdfa51567723a,
run 48327363366 GCC/Clang SUCCESS normal and sanitized compiler.
Each of twelve matrix configurations: all three Stage2/Stage3
components byte-identical, 101 oracle programs and 25 rejects.
Identical across all configurations:
lexer 4576 B 560f288c3ab133179c9798deee6404435af4c48cfced7b72529607e8929a5db7
parser 25984 B e8fb7d552c315d7dffb6554cea558d0779bb79010ca78e9588ae800feb9dc380
emitter 17680 B 2cd566d4c1a29b3b8f3194a93dbb3a07f968f71f0c87a63462213bbba83f73cf
Bounded bootstrap grammar self-hosting achieved. Recovery seed retained.

## Twentieth slice candidate: independent bootstrap CLI and bundle

sutlac-bootstrap.sh uses the three pinned native compiler executables.
It needs Bash, GNU coreutils and awk on Linux x86-64; no Python or
Stage0 invocation during compilation. It snapshots and verifies all
component bytes, frames a bounded 16384-byte source, checks each stage
exit, limits time and output size, validates ELF length/magic, publishes
an executable through exclusive hardlink creation in the output parent,
and cleans the private temporary directory. Assumes trusted host tools
and output parent; not an untrusted filesystem sandbox. No overwrite,
including dangling symlink and existing directory. Component pins are
deliberately version-specific. It does not execute generated programs.

test_bootstrap_driver.py independently seeds Stage2, removes Stage1,
then rebuilds Stage3 via the CLI and checks exact hashes, runtime
behavior, failure handling and concurrent exclusive publication. Exports
a manifest and provenance-bearing bundle only after the test gate.
test_bootstrap_bundle_regression.py compares the exported bundle
with Stage0 scalar/live code and independent Python oracle on held-out
mixed array/function/control/modulo/shift programs. Raw compile and
runtime timing recorded on the same host; compilation includes complete
CLI overhead. These are diagnostic measurements, not the frozen 5x
acceptance. A tar artifact preserves mode bits. Python remains a test
and initial seed/build orchestration tool; standalone native integrated
driver, full language parity, ownership, production and frozen 5x
remain open.

Twentieth slice accepted: af2fc23d6fa570cb96bf2c696875c26955d2cd96,
run 48328827680 GCC/Clang SUCCESS. Each of twelve mode/configuration
pairs: three pinned rebuilds, 29 CLI native programs, 12 rejects,
exclusive output race PASS. Each of four compiler configurations:
36 holdout programs, 216 inputs, 648 native executions. Artifacts
GCC 16295244579 (tar SHA256 84f0f11a3f58f29144504838bf352477e820e2f9663320ea04ef968e98ded143)
Clang 16296024901 (tar SHA256 eeb3b09a57fdc208c8bb36afe479e39e45b6a37f5eb32f5815bb2f70c8ff7e0c).
Same-host diagnostic, GCC normal, Xeon 6975P-C:
Stage0 scalar/live/selfhost ELF 1269/1136/1256 bytes;
runtime median 1373430/1366057/1621615 ns; compile median
1030873/1002376/20808615 ns. Full CLI wall includes verification,
framing, separate processes and publication. Not frozen 5x acceptance.

## Twenty-first slice candidate: register homes and modulo fusion

emit_bootstrap_registers.stc is an opt-in successor to the pinned
emitter. After independent IR validation, count main-body LOAD,
declaration and STORE references per local, assign up to three
highest-score locals (minimum two references, deterministic lower-ID
tie break) to r13..r15. Distinct fixed homes, no live-range aliasing.
Only main uses these registers; generated function bodies never touch
them, r12 remains the array arena base, Linux syscalls preserve them.
Initialization prefix and branch restrictions remain unchanged.
LOAD and STORE retain eight-byte padded slots, stack expressions
unchanged. No general CFG allocator, register spilling, or function
register allocation claimed.

For an adjacent literal right operand of validated unsigned remainder
that is a nonzero power of two <= 2^31, omit the constant push and
replace the guarded DIV path with AND qword [rsp], imm32 (divisor-1).
The mask is nonnegative and sign extension is exact. LHS evaluation
and earlier effects stay in order. Neither the literal nor remainder
can be a valid branch entry (nonempty incoming stack). Update size
and subsequent offsets in the sizing pass. Zero, dynamic and other
divisors retain original guarded path and exit 75 semantics.

test_bootstrap_registers.py builds the candidate via accepted Stage3
and Stage0, uses the candidate to rebuild itself twice, compares
binary equality and independently validates native behavior, exact
encoding reductions, actual register opcodes, malformed branch
targets, call custody and randomized holdout. Two 100000-iteration
same-module diagnostics, 31 raw process-wall samples per emitter.
Existing recovery bundle, pins and all historical paths are retained.
No new production or frozen rival performance claim.

Twenty-first slice accepted: fc4c66094633f523cadfd2f25b1b8a98683577a8,
run 48330638418 GCC/Clang SUCCESS normal and sanitized.
Each of four compiler configurations: 254 native differential
remainder cases, 46 holdout programs, 7 malformed IR rejects;
optimized emitter 20616 bytes, Stage2/3 SHA256
48c8d255f801721efbb4654b5667f99cdd92dba8bdfd7c4dbff2def429f9766c.
Normal GCC mixed_1009 median 1644314 -> 1523288 ns, ELF 1256 -> 1160 B;
power2_256 median 1662111 -> 1230885 ns, ELF 1256 -> 1128 B.
Normal Clang mixed 1195599 -> 1042114 ns and power2 1196130 -> 976147 ns.
Same-host internal diagnostics, not independent rival acceptance.

## Twenty-second slice candidate: exact reciprocal remainder

emit_bootstrap_reciprocal.stc extends the accepted register emitter
without changing the recovery path. For adjacent constant non-power-of-two
divisor 3 <= d < 2^31, precompute m=floor(2^64/d) with 64 binary
long-division steps. During those steps remainder < d, so doubling
does not overflow; the quotient fits u64 for d >= 3. At runtime let
qhat=high64(x*m), r=x-qhat*d. Since m<=2^64/d<m+1 and
0<=x<2^64, floor(x/d)-1<=qhat<=floor(x/d).
Therefore 0<=r<2*d and subtracting d exactly when r>=d returns x%d.
The native sequence uses unsigned MUL, immediate IMUL, SUB, LEA,
CMP and CMOVAE. Intermediate quotient product cannot exceed x.
The existing power-of-two path is unchanged; zero, dynamic and
larger non-power-of-two divisors retain checked DIV. The constant
operand and remainder cannot be branch targets under the verified
empty-stack entry invariant. No reordering of input/effects.
The reciprocal path is 48 bytes versus 40 bytes for old literal+DIV;
runtime benefit must be measured, not assumed.

test_bootstrap_reciprocal.py independently checks emitted magic bytes,
Python integer proof witnesses, native outputs over deterministic
boundary/random divisors, malformed IR, nested call/branch and
holdout programs, self-rebuild equality and same-host 31-sample
diagnostics for divisors 3, 1009 and 2147483647. No new public
compiler bundle or pin change. Full compiler acceptance requires
the exact hosted CI. No five-rival acceptance claim.

Twenty-second slice accepted: f41f741db871d4aa5401150541de24d7bb581770,
run 48331593859 GCC/Clang SUCCESS normal and sanitized compiler.
Each of four configurations: 118 divisors, 5068 paired native
cases, 39 holdout programs, 4 malformed rejects. Reciprocal emitter
22464 bytes, Stage2/3 SHA256
ebe1e3c9af14ff8a7dcf32fb940120cc0094faf9cebc7ef27b94ab8994f76ddf.
Normal GCC median ns (registers -> reciprocal):
d=3 1189985 -> 997455; d=1009 1297206 -> 1046409;
d=2147483647 1236165 -> 1019779.
Normal Clang: 1543941 -> 1285732; 1528997 -> 1294509;
1526680 -> 1280518. ELF 1160 -> 1176 bytes.
Internal same-host diagnostic, not frozen five-rival acceptance.

## Twenty-third slice candidate: per-function callee register homes

emit_bootstrap_callee_registers.stc is derived from the already
accepted main-register emitter (not dependent on the reciprocal
candidate). Score each verified body separately, assign up to three
distinct mutable local homes to r13..r15, keep immutable parameters
at their existing stack positions. Each function pushes precisely
the selected callee registers after its private frame allocation,
and returns by popping the result to rax, restoring saved registers
in reverse order, then leave/ret. No extra save instructions when
no home is assigned. Main requires no caller preservation.
r12 continues to hold the array arena. No live-range aliasing or
caller-saved scratch-register allocation claimed.

Select homes only after body validation; adjust all offsets in that
body for the extra prologue and account for epilogue size before
sizing the next body. Existing same-body branch target constraints,
declaration prefix, private parameter ABI and final return rules
stay unchanged. Prior power-of-two modulo fusion stays enabled.
Reciprocal and callee-home paths remain independent until combined
verification is available.

test_bootstrap_callee_registers.py checks zero through three saved
homes, actual native push/pop encodings, nested calls and preserved
caller values, loops, branches, break/continue, array and modulo
coexistence, 65 randomized nested-loop programs with five independent
inputs each, malformed IR and exact self-rebuild. Diagnostic runtime
compares the same module and same host with 31 raw samples per
emitter. A speedup is not assumed. No general CFG register allocator
or production/frozen performance acceptance claim.

Twenty-third slice accepted for correctness: a016f78c72f9c1b0a4539b0eebc7fd0791e7b274,
run 48332403361 GCC/Clang SUCCESS. Each of four configurations:
334 paired native cases and 6 malformed IR rejects. Self-rebuilt
emitter 21936 bytes, SHA256
8f4adc6abb7c5ba170a4b0fa0e4fb2fffcb938636693cf94b91acdc97619f861.
Performance is host-dependent and NOT universally accepted.
GCC on Intel Xeon 6975P-C, median ns reference -> callee homes:
4555213 -> 6470074 normal; 4538319 -> 6501561 sanitized seed.
Clang on AMD EPYC 9V74: 4939069 -> 4026100 normal;
4056494 -> 4021170 sanitized seed. ELF 1064 -> 1176 B.
Do not attribute this difference solely to GCC versus Clang:
host hardware differs, generated code is reproducible.
Keep the callee-home path opt-in, no default promotion.

## Twenty-fourth slice candidates: combined and immediate emitters

emit_bootstrap_combined.stc combines the exact accepted reciprocal
remainder path and per-body callee homes, preserving the previous
emitters unchanged. Both transformations are based on validated IR.
The sizing pass accounts for removal of the literal divisor, emitted
remainder code and saved-register prologue/epilogue. Existing
same-body branch constraints and caller custody remain mandatory.
The combined path is experimental because callee-home performance
regressed on the tested Xeon.

emit_bootstrap_immediate.stc is an independent path based on the
accepted reciprocal emitter, NOT on the callee-home path.
For validated ADD/SUB/XOR with an adjacent literal RHS that is
exactly sign-extendable from imm32, omit the eight-byte push and
replace stack arithmetic with a single padded eight-byte
ADD/SUB/XOR qword [rsp], imm32. Zero and negative sign-extended
constants are included; other constants and MUL retain old paths.
The skipped literal and fused operation are not valid empty-stack
branch targets. No change to input evaluation order, modulo zero
error, bounds error, or function parameter custody. Offsets and ELF
size are adjusted before publication.

test_bootstrap_combined.py compares four independently built emitters
(reciprocal, callee_registers, combined, immediate), rebuilds both
new emitters twice and compares exact bytes with Stage0-built emitter
output. It checks 636 immediate-boundary inputs, actual instruction
encodings, 300 randomized mixed function/remainder cases plus six
effect/branch cases, and seven malformed IR cases. Each case compares
all four native outputs to independent expected results.
Three diagnostic workloads (mixed, nested_calls, hybrid), 31 raw
process-wall samples per backend, randomized order, exact CPU/SHA.
No automatic selection, no default change, no general CFG allocator,
no independent frozen five-rival acceptance.

Twenty-fourth slice accepted for correctness: exact
115776ceac3c2e589671c9b129b485115f2e4e0d, run 48333311184
GCC/Clang SUCCESS normal/sanitized. Each of four configurations:
636 four-backend immediate boundary cases, 306 four-backend holdout
cases, 7 malformed rejects. Combined 23784 bytes, SHA256
db97118d2d8f806e6a7af3ba48d78f0d6e1fa0d1a726b388fdcd8beac0b290c4.
Immediate 23312 bytes, SHA256
c1192472d16864a1f89141be426eed60dfe86bd7e6403dab4a14648cb3db9a53.
Both Stage2/3 byte-identical. Normal GCC/Xeon median ns, order
reciprocal/callee/combined/immediate:
mixed 1280108/1497189/1380921/1297544;
nested_calls 4461456/6453476/6443980/4252779;
hybrid 4190239/5014558/4874886/3892674.
Normal Clang/EPYC: mixed 1059464/1121007/1118493/1025532;
nested_calls 5186970/4233125/4246735/4633263;
hybrid 2977996/3290699/3263558/2935472.
No global default selection justified, no frozen acceptance change.

## Twenty-fifth slice candidate: direct local self-update

emit_bootstrap_update.stc is based on the accepted immediate emitter.
For validated LOAD v, literal q, fused ADD/SUB/XOR, STORE v at
an empty-stack statement boundary, replace the three emitted
eight-byte slots with a direct immediate update of the same local
home. Only exact sign-extended imm32 and mutable initialized local
targets are admitted; no declaration or parameter writes, no
effectful expression, no reordering. Main uses its existing scored
r13..r15 homes; functions keep their existing frame slots. For frame
slot indices 0..15 use signed disp8 (-8 through -128), otherwise
disp32. Slot size is eight or sixteen bytes, including padding for
a wide slot assigned to a register. Size reduction 16 or 8 bytes.
The first LOAD's offset remains the fused instruction address for
branch entries; the internal literal, operator and STORE have
nonempty incoming stack and cannot be legal branch targets.
Independent verifier remains authoritative; offsets are updated
before publishing ELF. Recovery emitters and pin manifest unchanged.

test_bootstrap_update.py checks actual native opcode/operand bytes,
2016 paired boundary cases across signed imm32 limits, register
homes and private function displacement boundaries, 42 source
programs, six malformed IR cases, Stage2/3 byte equality and
independent Stage0-built emitter equality. Four 100000-iteration
diagnostic workloads with 31 randomized raw process wall samples
per backend. No universal speedup, general CFG allocator or
frozen 5x acceptance claimed until evidence.

Twenty-fifth slice accepted for correctness: exact
5e72d88006b56e403f1562e4f89969f74c1c4778, run 48408224171
GCC/Clang SUCCESS normal/sanitized. Each of four configurations:
2016 paired boundary cases, 42 source programs, six malformed rejects.
Stage2/3 emitter 25256 bytes, SHA256
828b594f474aa65b00cf4ef95cdc4ee7ecb87b5385c547f9a6054447f6f9fb97.
Both normal hosts Intel Xeon 6975P-C. Median ns immediate -> update:
GCC updates 542345 -> 318689, mixed 1336653 -> 1334450,
nested_calls 4400025 -> 4582442, hybrid 4040125 -> 4144261.
Clang updates 527870 -> 308286, mixed 1331894 -> 1316603,
nested_calls 4336713 -> 4529568, hybrid 3890129 -> 4125147.
Update path remains opt-in: function-heavy regressions observed.
No frozen five-rival acceptance change.

## Twenty-sixth slice candidates: strength and main-only update

emit_bootstrap_strength.stc derives from accepted immediate emitter,
not direct update. Validated adjacent RHS literal multiplication:
nonzero power of two across all u64 bits (including bit 63) becomes
SHL qword [rsp], imm8; remaining exact sign-extended imm8 constants
become POP RAX; IMUL RAX,RAX,imm8; PUSH RAX. Both sequences are
padded to eight bytes. Otherwise retain original multiplication.
Low 64-bit signed/unsigned multiplication agrees modulo 2^64;
shift count is 0..63. Constant zero still evaluates the LHS, so
input, modulo-zero, bounds and other earlier errors remain observable.
No reordering. The omitted literal is not a valid empty-stack
branch target. Adjust offsets by its exact 8/24-byte encoding.
Tests check actual encodings, all power-of-two and signed imm8
boundaries, independent wrapping oracle, mixed source programs,
malformed IR, exact self-rebuild and six runtime diagnostics.

emit_bootstrap_main_update.stc derives from accepted update emitter
but restricts direct local self-update fusion to main. Functions
keep accepted immediate instruction sequences; all previous
verification and ordinary main fusion remain. This separates the
effect of disabling function updates from other transformations.
The native oracle requires exact reference ELF bytes for isolated
function-update fixtures, exact optimized bytes for eligible main
updates, Stage2/3 equality, and four same-host diagnostics.
Neither path is default-promoted. No universal gain asserted.
Previous pinned recovery bundle, main and bootstrap branch unchanged.

Twenty-sixth slice accepted for correctness: exact
66c1890731140bbe9c3cdeca04f373066c499524, run 48422055238
GCC/Clang SUCCESS normal and sanitized seeds. Per configuration:
strength 387 constants/2709 paired native cases, 63 source programs,
5 malformed rejects; main_update 2016 paired native cases, 42 source
programs, 6 malformed rejects. Both Stage2/3 byte-identical:
strength 24240 B e7592841bc2db4e93d1e9290fb0357183fe89c351e5bac6cce5b61f088079e4a
main_update 25288 B 54a0682734061623a9207ce59227074629f3c33fa7e955d9ce8dd5330e14e1c7.
Normal GCC/EPYC 7763 main-update median 692030 -> 483542 ns;
normal Clang/Xeon 6975P-C 522585 -> 296239 ns. Nested calls
same bytes (1040) for main_update vs immediate; measured variation
not attributed to changed code. Strength nested-call medians
5578786 -> 5376319 ns and 4281933 -> 3947822 ns respectively.
Small differences on other workloads; no universal performance or
frozen five-rival acceptance.

## Twenty-seventh slice candidates: constant subtrees and strength/update union

emit_bootstrap_fold.stc derives from accepted strength emitter.
After each instruction is independently validated, bounded expression
stack tracks pure literal subtrees. A packed root/end index identifies
the first instruction and current emitted value; no unbounded recursion
or repeated subtree walks. Fold ADD/SUB/MUL/XOR and nonzero unsigned
MOD using wrapping u64 semantics. Only fold when both operands are
pure and known. Zero divisor retains the guarded runtime path, clears
constant provenance. LOAD, INPUT, CALL, array load, comparisons,
and shifts do not establish constant provenance. Lower stack entries
are preserved across nested expressions. Replace both emitted child
endpoints by one literal at the root's native offset. Branches may
enter at the original empty-stack root, not interior nonempty-stack
instructions. Recalculate subsequent size, retain IR validation and
error/effect ordering. Literal encoding can grow in some cases;
no general code-size or speedup claim. Tests compare complete pure
trees to independently generated literal-only native ELF, runtime
siblings, maximum 8190-op IR, branch/call/effect cases and exact
self-rebuild. 980 boundary, 360 random tree cases and one maximum-IR
case, 10 source fixtures and six malformed IR fixtures.

emit_bootstrap_strength_update.stc independently combines the
accepted strength and main-only update passes, no dependency on the
new folding candidate. Only main updates are fused, function frames
remain unchanged from strength. Tests rebuild the combined emitter,
compare both parents and combined on 490 held-out inputs and four
same-host performance diagnostics. Neither new path changes the
pinned recovery bundle or default selection. No full SSA or frozen
five-rival acceptance claim.

Twenty-seventh slice accepted for correctness: exact
bcc6ec184088cb1adb69ac04acabfedcafb6e4bb, run 48498184007,
GCC/Clang SUCCESS normal and sanitized seeds. Each configuration:
fold 980 paired boundary cases, 360 tree cases, max IR 8190,
10 source fixtures and 6 malformed rejects; strength_update 490
three-backend cases. Both Stage2/3 byte-identical:
fold 27088 B 887261582ea9d4cbba77cd9f2796688a896c955e1bedee172f5e4d798ba73ae2
strength_update 26048 B f0cfa8728f4ec38b34f695a6da6c9c637651181fd42ee4f66fb732c7d7af480a.
Normal GCC EPYC 9V74 fold 491761 -> 433362 ns; normal Clang
EPYC 7763 757782 -> 636764 ns, ELF 536 -> 496 bytes.
Combined-loop normal GCC strength/main_update/union medians
510940/388174/379381 ns; normal Clang 789822/584217/558198 ns.
Other workloads mixed, no global default promotion. No change
to independent frozen five-rival acceptance.

## Twenty-eighth slice candidates: conservative facts and identity removal

emit_bootstrap_propagate.stc derives from the accepted fold emitter.
Pre-read each bounded body into existing IR arrays, collect whether
any branch exists and which local slots are assigned by STORE.
Reset a 192-word facts table per body (known/value/mutation).
A declaration or straight-line assignment establishes a constant
only if its initializer is a verified pure constant expression.
In bodies with any branch, never establish facts for any slot
written by STORE anywhere in that body, including unreachable
stores. Branches cannot target the declaration prefix; consequently
known immutable initialized locals remain invariant for the body.
Functions cannot access caller locals or arrays in this grammar;
parameters never receive speculative facts. Existing verifier
validates all original operations before publication. Replace known
LOADs with exact literals and fold their pure arithmetic subtrees,
including shifts 0..63 on known inputs. No removal of STORE or
effectful operations; zero divisors remain runtime errors.
Fact tracking is conservative, not general CFG dataflow or SSA.
Pre-reading a complete bounded body may change rejection precedence
for simultaneously malformed and truncated IR; neither can publish
ELF. Sixteen arrays, 28 main locals, source 13042 bytes, 5422 tokens,
within current expanded Stage0 and bootstrap capacities.
Tests cover 1280 shift cases, 188 paired program cases, eight
rejects, branch/loop mutation, sequential updates, call isolation,
exact self-rebuild, and an invariant-expression runtime diagnostic.

emit_bootstrap_identity.stc is an independent candidate from accepted
strength. Remove the already-fused eight-byte operation for
x+0, x-0, x^0, x*1 and literal shifts by zero. The evaluated LHS
and its stack result stay intact. Original validation, error order,
branch-entry contract, and other operations unchanged. No elimination
of x*0 or x%1 via this identity rule. Tests require exact ELF
equality with original input-only expression, 264 paired boundary
and chained cases, ten source fixtures, five malformed rejects,
self-rebuild and a same-host diagnostic. No general dead-code
elimination, automatic promotion, or independent frozen acceptance.
Recovery path unchanged.

## Twenty-ninth slice candidate: bounded affine loop rewrite (R08/B12)

rewrite_affine_loop.stc is an opt-in native IR-to-IR pass. Its input
MUST first be accepted by the pinned native emitter; its output
MUST independently pass that same verifier before publication.
Not a standalone verifier or production driver. It preserves module
framing and all unrecognized instructions; relocates global jump
indices and per-body instruction counts. Admitted loop has precisely
unsigned i<n, x=x+C/x-C/x^C, i=i+1 and unconditional backedge,
with distinct initialized x,i,n slots, immutable bound within the
loop, literal C, and no external branch into interior instructions.
Counter and accumulator must be mutable, bound may be a parameter.
No calls, array access, syscalls, traps, or other effects in the body.
If i<n, k=n-i is exact and cannot underflow; unit counter reaches n
without wrapping, even when n=UINT64_MAX. Add/sub use x +/- k*C
modulo 2^64; XOR uses x XOR ((k%2)*C). Set i=n. Otherwise both
locals remain unchanged. All outer control flow and incoming head
edges are preserved. Capacity expansion +1/+3 IR instructions;
fall back unchanged if insufficient global capacity. This is a
restricted semantic rewrite, not a general loop optimizer or a
benchmark-specific answer table. Unsupported/aliased/effectful loops
and external interior entry must retain identical IR and native ELF.
Tests use both native self-hosted pass and independent Stage0-built
pass, original/transformed verification, Python closed-form oracle,
bounded native comparison, huge-count correctness only, multi-body
relocation, exact fallback and 31 randomized paired runtime samples.
A dedicated workflow avoids rerunning the active propagation/identity
matrix; it rebuilds the pinned recovery components as a prerequisite.
No frozen acceptance credit until independent five-rival workload
measurements on exact candidate. Current frozen ledger remains
288 compile PASS, 4/804 body PASS, 0/804 native process PASS,
0/804 Python subprocess PASS. The process-launch floor is a distinct
feasibility question, not justification to change the scored boundary.

Twenty-ninth slice accepted: ee52a4d8069229c808d68ca4b8ceced0215259ac,
run 48501134379 GCC/Clang SUCCESS normal and sanitized Stage0.
Per configuration: 972 paired bounded cases, 324 huge closed-form
cases, five changed programs, eight exact fallbacks.
Normal GCC Xeon 6975P-C median ns baseline -> affine:
ADD 3391660 -> 160126; SUB 3487262 -> 161409; XOR 3483003 -> 162675.
Normal Clang EPYC 7763:
ADD 3740510 -> 287456; SUB 3743216 -> 287347; XOR 3737304 -> 283790.
Same-host process-wall internal diagnostics (including launch),
NOT independent frozen five-rival acceptance.

## Thirtieth slice candidate: invariant runtime delta and arithmetic series

rewrite_affine_series.stc extends the accepted bounded loop pass,
retaining its original input/output verifier requirement. In addition
to literal RHS, admits a LOAD of a slot distinct from accumulator
and counter (may equal immutable-in-loop bound or parameter).
Original loop only writes accumulator and unit counter; this RHS
is therefore invariant. Same guarded k=n-i, wrapping k*C or parity
for XOR, final counter n, exact fallback and global relocation.
If RHS is the counter itself, admit only ADD/SUB in main (where
literal shifts are supported). For k=n-i>0, h=floor(k/2),
sum_{j=i}^{n-1} j = h*(i+n-1)+(k%2)*(i+h).
Pairs and possible odd middle term prove equality over integers;
each addition and multiplication can wrap modulo 2^64. Crucially
divide k before multiplying, never divide a wrapped product.
All intermediate subtraction/shift operations are safe; preserve
zero-trip behavior. Original input/effects outside loop unchanged.
Series rewrite emits 32 IR instructions vs original 13, budget
+19; invariant delta +1/+3. Reject accumulator alias, indexed XOR,
function indexed sums, interior branch targets and any unmatched
suffix/body. Legacy literal rewrite remains byte-identical.
test_affine_series.py independently validates 900 bounded and 540
huge cases (arbitrary u64), five mixed/nested/function programs,
seven exact fallbacks, three literal-path identities, and three
same-host runtime diagnostics. No general loop optimizer or frozen
5x acceptance claimed. Existing recovery components unchanged.

Thirtieth slice accepted: bc98c20f654667f2591459c3ab85127dea521eab,
run 48501916632 GCC/Clang SUCCESS normal and sanitized Stage0.
Per configuration: 900 paired bounded inputs, 540 huge inputs,
five changed programs, seven exact fallbacks, three legacy byte
identities. Normal GCC Xeon 6975P-C median ns base -> series:
invariant ADD 2580077 -> 175120; indexed ADD 2623608 -> 178496;
indexed SUB 2620300 -> 176187. Normal Clang EPYC 9V45:
1626054 -> 142544, 1606705 -> 142695, 1598683 -> 142614.
Same-host internal process-wall diagnostic, not independent rival
acceptance. Series literal and invariant forms accepted; indexed
function sums remain unsupported due to shift restriction.

## Thirty-first slice candidate: geometric recurrence

rewrite_geometric_loop.stc independently targets exact verified
unsigned unit-step loops i<n; x=x*C; i=i+1. C is a literal or an
invariant local/parameter (may equal the bound but not accumulator
or counter); no extra effects, aliases or interior branch entries.
Guard zero-trip, compute k=n-i, replace x by x*pow(C,k) modulo
2^64 and counter by n. A single shared 44-instruction helper is
inserted as function 0 only when at least one loop is admitted.
All existing function IDs in CALL are shifted by one and all branch
targets are relocated from the original global instruction indices.
The helper starts result=1, base=C, bit=1; for each active bit of
k, multiply result by base, square base and double bit.
For bit<2^63, k%(2*bit)>=bit tests the bit without relying on a
function shift opcode; handle bit63 separately before doubling.
Stop when k<bit. At most 64 bit iterations, wrapping u64 arithmetic,
no zero divisor. This is binary exponentiation in Z/(2^64);
0^0=1, original zero-trip guard remains. The helper must not
execute when no rewrite is admitted. Global capacity cost is 44+1
for the first rewrite, +1 for each additional rewrite. If already
64 functions or insufficient IR capacity, retain original IR.
Original and rewritten IR independently verified by pinned emitter;
the rewriter is not a standalone verifier or a default driver.
Tests compare native self-hosted and Stage0-built rewriters, Python
pow(c,k,2^64), 936 paired bounded cases, 1008 huge cases, five
changed programs, nine exact fallbacks, idempotence and three
same-host one-million-iteration diagnostic workloads. No frozen
five-rival acceptance or universal speedup until exact evidence.

Thirty-first slice accepted: a97fde8d629b4d137f835ec1ad50ee0790c6e1d3,
run 48503506585 GCC/Clang SUCCESS normal and sanitized Stage0.
Per configuration: 936 paired bounded inputs, 1008 huge exponent
cases, five changed programs, nine exact fallbacks, idempotence.
Normal GCC/EPYC 7763 median ns base -> geometric:
C=3 3421485 -> 288158; C=UINT64_MAX 3432726 -> 288869;
C=0 3439780 -> 292005. Normal Clang/Xeon 6975P-C:
2492846 -> 161347; 2683902 -> 162023; 2749717 -> 161348.
ELF 656 -> 1080 B. Same-host process-wall internal diagnostic,
not independent five-rival acceptance.

## Thirty-second slice candidate: guarded Fibonacci recurrence

rewrite_fibonacci_loop.stc independently admits precisely the
verified 17-op loop i<n; t=a+b; a=b; b=t; i=i+1 with five
distinct initialized slots (including bound), mutable a,b,t,i,
unit counter and no interior branch entry. Preserve zero-trip
behavior including old t. For k=n-i>0, exponentiate the symmetric
matrix [[0,1],[1,1]] modulo 2^64 and apply it to the original
vector [a,b]. The 112-op helper takes k,a,b,selector; it returns
the selected component. Starting p=0,q=r=1, matrix squaring
updates p'=p*p+q*q, q'=q*(p+r), r'=q*q+r*r from old values.
Selected powers update the vector with a temporary. Bit testing
and high-bit handling follow the accepted geometric helper;
at most 64 iterations per call. Compute new a into t first,
compute new b from original a,b, then assign a=t,t=b,i=n.
Two helper calls avoid adding a new tuple-return ABI. This is
O(log k), not a general matrix or recurrence recognizer.
Insert one helper at function ID 0 only if admitted; shift old
CALL IDs and remap global branch targets. Expansion 112+9 for
first loop, +9 thereafter; exact fallback at function/IR limits.
Original and transformed IR must independently pass pinned emitter.
No default driver changes. Tests compare native self-hosted and
Stage0 rewriter bytes, independent Python fast doubling, 840 paired
bounded cases, 896 huge cases, four mixed programs, eleven exact
fallbacks, short input and idempotence. 31 randomized paired
samples for 1k and 1m iteration diagnostics. Small-loop overhead
may outweigh benefit; no universal speedup or frozen acceptance.

Thirty-second slice accepted: 922e569ee0c0a25866b883a57d75c7e8f7d5b5d1,
run 48505962719 GCC/Clang SUCCESS normal and sanitized Stage0.
Per configuration: 840 paired bounded inputs, 896 huge cases,
four changed programs, eleven exact fallbacks. Normal GCC Xeon
6975P-C 1m median 3097776 -> 169758 ns; normal Clang on Xeon
3063943 -> 180876 ns. At 1k iterations 158760 -> 157596 ns
(GCC) and 159979 -> 158674 ns (Clang). ELF 856 -> 1896 B.
Two helper calls, no tuple ABI. Same-host internal process-wall
diagnostics, no independent five-rival acceptance.

## Thirty-third slice candidate: affine multiply-add composition

rewrite_affine_recurrence.stc independently targets exact 15-op
verified loop i<n; x=x*C+D; i=i+1. C and D independently literal
or invariant slots, possibly equal each other or bound but neither
accumulator nor counter. Original verifier must validate all input;
no interior entry, effects, extra writes, nonunit counter or alias.
For positive k=n-i, T(x)=C*x+D modulo 2^64. Compose T with itself:
C'=C*C, D'=D*(C+1). Binary exponentiation applies selected powers
to the original x. This holds for every C including 0,1, even and
odd; no division by C-1 or modular inverse assumption. Same
geometric bit test and high-bit special case, at most 64 iterations.
Single 56-op helper, four immutable parameters k,C,D,x; four
private mutable locals. One helper call, preserve final i=n and
zero-trip behavior. Replacement 14 IR ops versus original 15;
conservatively require 56 free IR slots and one function slot
before first rewrite, even if multiple rewrites could free space.
All original CALL IDs shift by one only if helper inserted,
global jumps relocated; exact fallback otherwise. Both original
and transformed IR verified with pinned emitter. No default
promotion. Test matrix: 111 coefficient pairs x four operand
forms x 11 bounded inputs = 4884 paired cases, 2664 huge cases,
four mixed programs, eleven exact fallbacks, short input and
idempotence. Independent left-to-right generic 2x2 matrix oracle
rather than emitted right-to-left affine composition. Diagnostic
1m iterations with 31 randomized process-wall samples each.
No generalized multi-state recognition, array elimination, or
independent frozen 5x acceptance claimed.

Thirty-third slice accepted: 9e5ad7c3f22f8e78be64792cd7bb84749a7aab51,
run 48509155611 GCC/Clang SUCCESS normal and sanitized Stage0.
Per configuration: 4884 paired bounded, 2664 huge cases, four
changed programs, eleven exact fallbacks. Normal GCC EPYC 9V45
base -> affine ns: C=3,D=17 2069550 -> 163053; C=D=MAX
2073847 -> 166828; C=0,D=7 1993146 -> 152948.
Normal Clang EPYC 9V74: 3033122 -> 244283, 3531213 -> 257964,
3533136 -> 256391. ELF 728 -> 1232 B. Same-host internal
diagnostics, not frozen rival acceptance.

## Thirty-fourth slice candidate: branchless indexed XOR series

rewrite_xor_series.stc extends accepted arithmetic series only for
main-body x=x^i; i=i+1 under existing exact unsigned i<n pattern,
distinct slots and no interior entry/effects. Let P(t)=XOR of
[0,t). For t mod 4 = 0,1,2,3 respectively P(t)=0,t-1,1,t.
Equivalent branchless expression:
P(t)=((t XOR 1)*(t mod 2)) XOR ((t SHR 1) mod 2).
Then x'=x XOR P(n) XOR P(i), i'=n when i<n. No n+1 overflow;
all u64 boundaries exact, zero-trip unchanged. Existing strength
emitter can lower mod 2 to mask and constant arithmetic without
DIV. Original and rewritten IR must independently verify.
34 replacement ops versus 13 original, +21 capacity budget.
Functions retain existing fallback (shift limitation); previous
literal/invariant/arithmetic-series rewrites remain identical.
Local independent iterative prefix check 65536 values PASS;
not native CI acceptance. test_xor_series.py compares original,
rewritten pinned and strength-emitted binaries on bounded and
arbitrary-u64 cases, independent mod-4 oracle, exact fallback,
legacy IR identity, and raw 31-sample diagnostics at 1k/1m trips.

## Microarchitecture research admission policy

Prioritize exact algorithmic elimination, verified native register-only
recurrences, array producer-consumer fusion, reciprocal arithmetic,
LEA forms, bounded superoptimization, GFNI/PCLMUL with exact feature
checks and portable fallbacks. Model latency/throughput and dependency
chains independently from instruction counts. SIMD/SWAR only for
matching lane widths and proven cross-lane carry semantics. CPUID
and OS extended-state checks required before optional vector ISA.
Macro-fusion/alignment/prefetch must be same-host A/B measured; no
unconditional 64-byte alignment or universal port claims. VM aliasing
is appropriate only for proven ring/view semantics; page mapping,
TLB and pointer work have nonzero costs. JIT only as explicit
separate experiment with RW->RX publication, no RWX, safe code lifetime,
synchronization and setup costs included. Do not substitute approximate
floating-point Binet for exact wrapping u64. Pisano period for 2^64
is 3*2^63, not a small LUT. GFNI byte matrix, carryless multiplication
and AES operations do not implement arbitrary integer matrix multiply.
No benchmark-specific precomputed answer tables, no timing-boundary
changes. No default or recovery modifications. GPU/OCAK remains
outside this CPU slice. Frozen ledger remains 292/2700.

Thirty-fourth slice accepted: 320b09109fd65fd9bb7259143ea9fc176a33ff77,
run 48509942451 GCC/Clang SUCCESS normal and sanitized Stage0.
Each configuration: 1633 three-way bounded, 1325 huge cases,
three changed programs, six exact fallbacks, six legacy identities.
Normal GCC Xeon 6975P-C 1m median ns base/rewritten/strength
2775566/171796/161470; normal Clang 2703188/180414/179611.
ELF 600/864/720 B. Internal diagnostic only.

## Thirty-fifth slice candidates: direct array access and forwarding

emit_bootstrap_array_direct.stc independently extends accepted
strength. For validated literal index within declared array length,
LOAD replaces literal push + 32-byte checked access with eight-byte
PUSH qword [r12+disp32]. STORE with literal index and a single literal
or local LOAD value replaces index push and checked store with
eight-byte POP qword [r12+disp32], retains RHS evaluation. Max
displacement (16*8192-1)*8=1048568; fits signed disp32.
No stack-base addressing ambiguity: array base is r12, not rsp.
Preserve original IR depth and validation, adjust native offsets;
branch entry at first index literal retains original native address.
Other indices/expressions and all potentially OOB accesses retain
original checked instructions, preserving runtime error precedence.
Array allocation and mmap failure behavior unchanged. Eligible read
or store saves 32 bytes of encoding. Not a universal latency claim.

rewrite_array_forward.stc independently scans verified module IR
for adjacent literal index, pure literal/local value, STORE, same
literal index, same array LOAD. Require in-bounds index and no
incoming edge to either instruction of the read. Replace read by
a copy of the pure value producer; remove only LOAD, retain STORE
and allocation. Local value cannot change between adjacent operations.
No dynamic indices, alias speculation, forwarding across writes or
calls, or elimination of observable errors. Global branch targets
and body lengths remapped. Original and transformed IR must both
pass pinned verifier. Not general memory SSA, dead store elimination,
or full array materialization removal.

test_array_direct_forward.py validates exact instruction bytes,
all array sizes up to 8192 and 16-array displacement, OOB/short
input ordering, distinct arrays, branch entry, 80 independent
random array programs, six malformed cases, exact Stage0/native
rewriter agreement and direct emitter self-rebuild. Three-way
strength/direct/forward runtime diagnostic on 100000 iterations,
31 randomized samples. No default promotion or frozen 5x claim.

Thirty-fifth slice accepted for correctness: exact
6ee122eee4da68dafcb51e1da43ef3a593aa18f6, run 48510829445,
GCC/Clang SUCCESS normal and sanitized Stage0. Per configuration:
504 three-way boundary cases, 93 programs, six malformed rejects.
Direct emitter self-rebuild 26064 B, SHA256
91a9e47308b9658756aa68edde1ae853ced8af8707c4003584ec27eb02c9c821.
Normal GCC Xeon 6975P-C 100k iterations median ns
strength/direct/forward: 538433/585559/618714.
Normal Clang EPYC 9V45: 443300/543999/448057.
ELF 624/560/560 B. Smaller encoding did not improve this workload;
do not promote either optimizer by default. No frozen acceptance.

## Thirty-sixth slice candidate: dead array store elimination

rewrite_array_dead_store.stc independently consumes verified IR.
Main-body arrays cannot escape or be read by functions in the current
grammar. Conservatively mark every LOAD of each array, reachable
or not. Remove a complete three-op STORE statement only when
its index is a literal strictly inside the declared array length,
its RHS is exactly one pure literal/local LOAD, and either the
array has no reads anywhere or the immediately following complete
pure store overwrites the identical cell. No intervening instruction
or observation. Exclude interior branch entry; incoming edge to
the removed statement head relocates to its surviving successor.
All dynamic indices, potentially OOB accesses, calls, input,
arithmetic RHS and their effects remain. Retain every array
declaration and original mmap allocation, including failure behavior.
Relocate global branch targets and body lengths. Original and
each intermediate/transformed IR must pass pinned emitter.
Compose independently accepted forwarding before DSE to eliminate
the now-unobserved pure stores. No global memory SSA, array allocation
elimination or speculative aliasing. Test 270 three-way boundary
cases, 115 program cases, exact fallback, idempotence, independent
array oracle, Stage0/native rewrite agreement and a 31-sample
diagnostic comparing direct, DSE and forwarding+DSE.
No default promotion or frozen acceptance without evidence.

Thirty-sixth slice initial gate FAILED: e9a6c95134877f110ae890cf1b40a64a668e007d,
run 48511501894, both GCC/Clang failed at test_array_dead_store.py:35
single-pass idempotence assertion during randomized cases. Each
normal seed passed 270 boundary cases before the failure. Sanitized
DSE and performance diagnostic NOT_RUN. No acceptance.
Correction: reverse scan with cached next-surviving original
instruction index (reuse mapped before relocation) settles overwrite
chains across already removed pure stores in O(IR) time. Existing
idempotence and all runtime oracle assertions retained. New explicit
chains of 3,4,17,64,1024 overwrites separated by unread array stores.
New exact SHA requires independent CI; do not reuse failed evidence.

## Thirty-seventh slice candidate: basic-block memory facts

rewrite_array_block_facts.stc tracks literal in-bounds stores within
a straight-line block. A 4096-entry direct-mapped table stores full
array ID/index key, u64 value and epoch; hash collisions only forget
facts, never imply equality. Reset epoch on every incoming branch
target, branch terminator and any unrecognized STORE (including
dynamic index, local RHS or effectful expression). No epoch wrap
under the 8191-op bound. Calls cannot access arrays in the current
grammar; calls and input/output stay in place. A literal in-bounds
LOAD with exact current fact replaces index+LOAD by value literal.
Retain original STORE, allocation and errors; only remove proven
in-bounds read. Remap global branches and body sizes. Verify original
and every transformed module independently with pinned emitter.
Compose with corrected DSE to remove now unobserved stores.
This is local memory propagation, not general CFG Memory SSA.
Nested loads may expose new literal indices on later passes; no
general one-pass idempotence claim. Test explicit shrinking nested
stages, retained idempotence on existing simple fixtures, branch
joins, loops, collision keys, unknown writes, OOB/short input,
120 randomized native oracle programs, and 31-sample diagnostics.
No default promotion; frozen 5x remains unchanged.

Thirty-sixth corrected and thirty-seventh slices accepted: exact
e9ac44457ae4aa3c32a3920a9f589611505a5ff4, run 48512294817,
GCC/Clang SUCCESS normal and sanitized Stage0.
Per configuration: DSE 270 boundary, 5 fixed-point chains, 115
program cases; block facts 135 programs and 3 nested stages.
Normal GCC Xeon 6975P-C DSE median ns direct/dse/forward_dse
581199/580775/451693; Clang EPYC 9V45 529574/528001/336094.
ELF 560/560/544 B. Block facts GCC base/facts/facts_dse
771881/664421/525427; Clang 490025/462223/385888.
ELF 600/584/568 B. Internal same-host 100k process-wall
diagnostics, not independent frozen acceptance.

## Thirty-eighth slice candidate: versioned local-value memory facts

rewrite_array_version_facts.stc extends accepted block facts to
in-bounds literal-index stores with a single local LOAD RHS.
Table entries include full array cell key, epoch, producer kind,
literal or local slot, and saved version of the local. Each
validated DECL/STORE to a local advances its version. Replace a
known array LOAD by the original local LOAD only while versions
match; literal facts unaffected by unrelated local writes.
Epoch reset on branches, targets and unrecognized array stores
as before. No version/epoch overflow under 8191-op bound. Calls
cannot mutate caller locals or arrays in current grammar.
Retain all allocation, stores, dynamic bounds, input and failures.
No snapshot reconstruction, speculative alias, global CFG merge,
or general Memory SSA. Original and every intermediate module
must verify independently. Same full-key collision protection.

New integration fixture is a real optimization chain:
array store of runtime-invariant c; accumulate x+=array[k];
unit counter. Version facts replace read with c; DSE removes
unread pure store; accepted affine series eliminates the loop.
No relaxation of original input/output verifier or allocation
header. Four-way native comparison on 175 program fixtures,
280 bounded loop cases, 160 huge closed-form cases, short
input and original literal-only pass fallback. 31 samples per
stage for 1m trip diagnostic. The composed path is experimental;
do not claim runtime gain until native acceptance. No frozen
five-rival workload credit, no default/recovery changes.

Thirty-eighth slice accepted: d45a902b8687d0d3d1f5f49f33e18fbc3ee8a490,
run 48513086409, GCC/Clang SUCCESS normal and sanitized Stage0.
Per configuration: 175 four-way programs, 280 bounded and 160 huge
closed-form cases. Both normal hosts Xeon 6975P-C. Median ns
base/version/version_dse/version_dse_series:
GCC 5107630/5377510/3805354/160093;
Clang 5128441/5388188/3825752/173327.
ELF 720/720/704/720 bytes. Combined path wins on admitted loop;
version alone regresses. No default promotion or frozen acceptance.

## Thirty-ninth slice candidate: LEA instruction selection and fusion

emit_bootstrap_lea.stc independently derives from accepted strength.
For exact adjacent RHS multiplier 3/5/9, substitute POP RAX;
LEA RAX,[RAX+RAX*2/4/8]; PUSH RAX, padded to eight bytes.
For a following verified signed-disp8 ADD/SUB immediate, fuse both
eight-byte instruction sequences into one eight-byte POP/LEA/PUSH
block using [RAX+RAX*scale+disp8]. SUB requires the negated u64 bias
to sign-extend exactly from eight bits; e.g. subtract 128 allowed,
subtract -128 not allowed. All arithmetic is modulo 2^64. No
memory access by LEA itself, no assumption of zero latency or
execution on AGU ports. Retain LHS evaluation, original verifier,
nonempty stack branch-target exclusion, all other immediates,
effects and traps. Skip the earlier multiplication only when
fusion admitted and adjust offset/size by eight; otherwise
preserve existing encoding length. No reassociation or flag-use
changes (IR comparisons generate their own flags).
Local x86-64 isolated instruction-byte execution with W^X pages:
771 sequences, 28527 independent u64 oracle results PASS.
Not a self-hosted emitter acceptance or timing measurement.
test_bootstrap_lea.py requires Stage2/Stage3/Stage0 equality,
19220 paired native boundary cases, exact instruction bytes and
length checks, 99 source programs, four malformed cases, six
same-host 100k-loop diagnostics with 31 randomized samples.
No general instruction selector or automatic microarchitecture
cost model yet. No default promotion, no frozen 5x credit.

Thirty-ninth slice accepted: b01f31467a807da4b6b2c1d69198b95c63a93fa5,
run 48513675933 GCC/Clang SUCCESS normal/sanitized Stage0.
Each configuration 19220 paired cases, 99 source cases, four
rejects, exact self-rebuild 26696 B SHA256
6287a9561045cffe2371cbd0b08fb098efb93b0bf8c9289b5b59ad241f8e06fc.
Normal GCC Xeon 6975P-C fused 3/5/9 median ns strength -> LEA:
469453 -> 442820, 464083 -> 442530, 463988 -> 439690.
Normal Clang EPYC 9V74: 414377 -> 398833, 414656 -> 397821,
418042 -> 405273. Unfused cases mixed, no general LEA preference.
No independent frozen acceptance change.

## Fortieth slice candidate: GF(2) carry-less native IR primitives

emit_bootstrap_clmul.stc extends LEA emitter with opt-in IR opcodes
27 (low 64 bits), 28 (high 64 bits) of unsigned 64x64 polynomial
multiplication over GF(2), unreduced 128-bit result. Both consume
two u64 operands and push one u64. Mode 0 checks CPUID leaf 1 ECX
bit 1 for legacy PCLMULQDQ, using XMM0/XMM1 and preserving RBX.
Linux x86-64 SSE2 baseline; no AVX/AVX512 or XGETBV requirement.
When feature absent, scalar SHLD/SHL/SHR and XOR convolution,
at most 64 iterations. Mode 1 emits scalar-only block, for
portable fallback and forced-path differential; any other mode
rejected. No unchecked hardware mode. CPUID per auto operation
is intentionally retained and included in timing; not yet a
cached dispatch, and may regress dense repeated products.
Both variants preserve RBP, R12-R15, RBX and expression stack.
Clobber only scratch registers/flags. Existing IR operations
and source parser unchanged; no source-level clmul syntax yet.
All four code blocks independently reproduced by GNU assembler
clmul_encoding_reference.S; 88/96/48/48 bytes. Reference assembly
is test provenance only, never linked to self-hosted compiler.
Local x86-64 host reported pclmulqdq. W^X isolated native execution
checked 9280 operand pairs x four blocks = 37120 results against
independent Python polynomial convolution, PASS. A genuinely
non-PCLMUL host was not tested; forced scalar mode is not that test.

Native CI gate: 6208 auto/scalar pairs per configuration, existing
portable source implementation cross-check every 16th pair,
128 function/array/live-local cases, eight malformed IR cases,
three legacy ELF identities, short input, exact assembled
machine bytes, Stage0/Stage2/Stage3 self-rebuild, 31 randomized
process-wall samples at 1k and 100k dependent products.
No full GFNI matrix, source parser integration, feature cache,
or independent frozen 5x acceptance claim. No default promotion.

Fortieth slice correctness accepted: 137621bf5e0de721d5fa85fdd03d82d452a17060,
run 48515737765 GCC/Clang SUCCESS normal/sanitized Stage0.
Each configuration: 6208 operand pairs, 128 call cases, eight
rejects, three legacy identities; exact self-rebuild 29872 B
SHA256 2687a68a58db5c9a5a167b48da5be8032171c989c2fcc037c50af72375680648.
Normal 100k trip median ns scalar -> per-operation CPUID:
GCC EPYC 7763 21758501 -> 149241553;
Clang Xeon 6975P-C 20407500 -> 183901487.
Severe regression despite instruction acceleration. Not default.
No independent frozen acceptance.

## Forty-first slice candidate: process-entry cached GF2 dispatch

emit_bootstrap_clmul_cached.stc preserves new opcode semantics
and forced scalar path. If any mode-0 GF2 operation exists in
any verified body, emit one 16-byte CPUID prologue at ELF entry,
before initial JMP. Reserve EBX/RBX for ECX bit 1 (0 or 2) across
all generated code; existing scalar/array/syscall/LEA/call paths
do not allocate or mutate RBX. No external ABI calls or threads
in current grammar. Linux x86-64 baseline assumes uniform
exposed PCLMUL feature across CPUs on which process can run.
All original bodies and their native offsets shift uniformly
by 16 bytes, so internal relative jump/call displacements remain
valid; initial JMP relative displacement unchanged. ELF entry
stays at offset176, file and memory size each grow 16. No prefix
for modules without auto GF2, preserving original binary identity
including scalar-only modules. Auto operation tests EBX then
runs PCLMUL or scalar fallback, 72/80 bytes versus 88/96.
No RWX or runtime rewriting. Reference assembly emits exact
264 bytes including 16-byte init and 72/80/48/48 blocks.
Local W^X isolated native test on PCLMUL-capable host: 9280
pairs x four cached/forced-absent low/high blocks, 37120 PASS.
CI requires native emitter self-rebuild, exact independent
assembly bytes, one CPUID in controlled auto fixtures, no CPUID
in scalar, original scalar binary identity, 6208 pairs against
auto/scalar/test-only forced-absent ELF, 128 call fixtures plus
64 forced-absent call checks, arrays, syscalls, live locals,
eight malformed IR cases and legacy identities. Test-only copy
replaces startup with XOR EBX,EBX and NOPs before execution;
no executable page writes and no unsafe force-hardware mode.
Benchmark 1k/100k trips, 31 randomized samples each: cached,
forced scalar, forced absent branch, original per-op CPUID.
No non-PCLMUL physical CPU test, parser integration or GFNI yet.
No default promotion or independent frozen 5x acceptance.

Forty-first slice accepted: af8f46b35de9994336a057a63fbb683762c7e1b4,
run 48516642109 GCC/Clang SUCCESS normal/sanitized Stage0.
Each config 6208 operand pairs, 128 call cases, 64 additional
forced-absent call checks, 8 rejects, 3 legacy identities.
Exact self-rebuild 29864 B SHA256
667cf8fa288da254ae652a5079002c1f4a6617fd4a6f163e92618e10f318a741.
Normal 100k trip median ns per_op/scalar/forced/cached:
GCC Xeon 6975P-C 183462078/20410550/17787204/824033;
Clang EPYC 7763 149922357/21562884/21878872/1083726.
Same-host internal diagnostics; no frozen independent acceptance.

## Forty-second slice candidate: dual-output GF2 product fusion

emit_bootstrap_clmul_pair.stc adds IR opcode 29, consuming two
u64 operands and leaving low then high (high on stack top) of
one unreduced GF(2) product. Depth unchanged, require depth>=2;
mode 0 uses cached feature bit with scalar fallback, mode 1
forces scalar, all other modes rejected. Native 88/48-byte
blocks, independent clmul_pair_reference.S. One PCLMUL with
two extracts, or one scalar convolution with two pushes.
This is an expression stack pair, NOT a source tuple ABI or
independent multiple-local store operation. Consumers obey
existing verifier depth rules. No source parser change.
rewrite_clmul_pair.stc matches adjacent pure literal/local
operand producers A,B,CLMUL_LO,A,B,CLMUL_HI with identical
ordered operands and mode; replaces with A,B,CLMUL_PAIR.
Reject interior branch entry, different mode/order, input,
calls and other effectful producers. Both original and
transformed IR must verify with their respective emitters;
relocate body sizes and jumps. All old IR remains unchanged
otherwise. No general CSE or CFG-wide recognition.

Local W^X x86-64 execution verified assembled reference:
9280 operand pairs x cached hardware/forced-absent/scalar
paths, 27840 pair results (55680 u64 words) PASS against
independent polynomial convolution. No actual unsupported
physical CPU test. CI: 49664 paired cases per configuration
across ADD/SUB/MUL/XOR consumers, forced absence, exact
assembly bytes, source emitter self-rebuild, 128 function and
576 literal/local cases, four exact fallbacks, five malformed
cases. 31 randomized samples for 1k/100k trips comparing
separate and paired auto/scalar. No default promotion or
independent frozen 5x acceptance.

Forty-second slice initial gate FAILED: exact
440fd2131ac48d6e06cb76697ea213de0de8da5d, run 48517680852,
both GCC/Clang normal Stage0. Pair emitter self-rebuild passed
31400 B SHA256 e86154119e80686be4e5b305ddb9d216e18842d1c9f55b34a1aa1b0c266443b5.
Failure in test_bootstrap_clmul_pair.py exact size assertion
before runtime boundary cases. Original auto blocks 72+80
plus two eliminated local loads 16 minus pair block 88 = 80
bytes saved; scalar 48+48+16-48 = 64. Correct incorrect
88/72 expected values to 80/64, retain exact byte assertions
and every runtime oracle. Full pair acceptance NOT_RUN at failed
SHA. No change to pair emitter or rewriter for this correction.

## Forty-third slice candidate: opt-in GF2 source intrinsics

parse_bootstrap_clmul.stc derives independently from pinned
bootstrap parser. Four reserved identifiers clmullo(a,b),
clmulhi(a,b), clmulslo(a,b), clmulshi(a,b) map respectively
to op27/28 mode0 and op27/28 mode1. Exactly two expressions
required; reject empty, missing/extra operands and reserved
name collisions in functions, params, locals or arrays.
Reuse nested call-expression stack markers 322..325, separate
from function IDs 256..319, shifts 320..321 and array markers
512+. Supports main and function bodies. No new lexer token,
tuple ABI, implicit reordering or unchecked hardware path.
Opt-in grammar intentionally reserves four formerly usable
identifiers; pinned original parser and driver unchanged.
Existing shift, function and array paths retained. Source-to-IR
gate verifies exact opcode streams and independently verifies
unfused then fused IR. Stage0/native parser outputs agree;
self-rebuild from own source using pinned emitter. 6208 paired
operand cases, seven mixed source programs, 52 malformed source
rejections, five legacy IR identity fixtures. Explicit
short-input and modulo-by-zero ordering. Existing pair correction
and source gate both require exact fresh CI. No independent
frozen 5x credit, no default driver promotion.

Forty-second corrected and forty-third slices accepted:
21fbca2787e25aa0171231c091939a16d62b6b9b, run 48528156877,
GCC/Clang SUCCESS normal/sanitized Stage0.
Per configuration: pair 49664 native cases, 128 function,
576 mixed constant/local, four fallbacks, five rejects; source
6208 paired cases, seven programs, 52 rejects, five legacy identities.
Self-rebuild pair 31400 B SHA256
e86154119e80686be4e5b305ddb9d216e18842d1c9f55b34a1aa1b0c266443b5;
parser 27432 B SHA256
d97858f5948fc2ed9ae70c58c71470c787745fc3b99bb57305e72d681b78d562.
Normal 100k process-wall median ns separate0/pair0/separate1/pair1:
GCC Xeon 6975P-C 759552/685742/20332259/10005205;
Clang EPYC 7763 1068544/872550/21560765/11538135.
ELF 816/736/744/680 B. No frozen independent acceptance.

## Forty-fourth slice candidate: packed GFNI byte matrix

emit_bootstrap_gfni.stc adds opcode 30, two u64 operands x,m
and one u64 result. For each of eight independent bytes of x,
output bit i is parity(input byte AND matrix byte 7-i);
same 8x8 GF(2) matrix for every byte. Zero affine bias only.
Mode 0 uses guarded legacy XMM GF2P8AFFINEQB, mode 1 scalar
parity algorithm; other modes rejected. No AVX state use.
If any auto GFNI op exists, startup checks CPUID max leaf,
leaf1 ECX bit1 and leaf7 subleaf0 ECX bit8; preserve PCLMUL
flag in EBX low bits, GFNI at RBX bit40. Existing PCLMUL tests
EBX only; GFNI tests bit40. Reserve RBX across emitted code.
Uniform 56-byte entry shift keeps body-relative offsets.
When no auto GFNI op exists, previous startup and all old
encodings remain identical. Linux x86-64 uniform CPU feature
assumption retained. Independent GNU assembly reference:
56/96/64 bytes init/auto/scalar. Scalar executes eight rows
per byte with parity and rotates; no memory tables. No source
intrinsic yet, no general integer matrix or AVX512 claim.
Local actual host exposes PCLMUL but not GFNI. W^X execution
7900 operand pairs, 15800 forced-absent/scalar results PASS
against independent parity oracle. GFNI hardware path NOT_RUN
locally; no unsafe forced hardware. CI requires exact reference
bytes, emitter self-rebuild, 7900 three-path cases, 100 mixed
GFNI/PCLMUL cases with independent feature flags, four rejects,
nine legacy identities, short-input behavior and diagnostics
1k/10k with 31 randomized samples. Report hardware feature
availability separately from fallback success. No default
promotion or frozen 5x acceptance.

Forty-fourth slice accepted: c0eb6cff241560386f201e254373111c94bc3298,
run 48529117912 GCC/Clang SUCCESS normal/sanitized Stage0.
Each config 7900 three-path cases, 100 mixed cases, 4 rejects,
9 legacy identities. Self-rebuild 33808 B SHA256
6bccba0babb8a544f1a901ef71424076e99ba7f1c037c2135804ab6614c0497a.
GCC Xeon 6975P-C host exposed GFNI: 10k normal median ns
scalar/forced/auto 841675/840556/200455 (4.20x vs scalar).
Clang EPYC 7763 host lacked GFNI: 1001979/1005536/1002310,
real unsupported-feature fallback passed. ELF auto 776/scalar 688 B.
Internal process-wall diagnostic; no frozen acceptance.

## Forty-fifth and forty-sixth slice candidates: GFNI source and composition

parse_bootstrap_gfni.stc extends accepted CLMUL parser with
gfni8(x,m) and gfnis8(x,m), opcode 30 modes 0/1. Reserve these
two identifiers only in this experimental grammar; exact binary
arity and nested call markers 326/327. Pinned default unchanged.
test_bootstrap_gfni_source.py gates 7900 paired cases, seven
mixed programs, 26 rejects, nine parent IR identities, exact
source IR, self-rebuild and native CLMUL/GFNI composition.

rewrite_gfni_compose.stc matches contiguous literal matrix
and op30 pairs of the same mode. A followed by B becomes B*A
in GF(2); compute each packed output row as XOR of rows of A
selected by the corresponding B row. Eight rows by eight bits
with explicit u64 rotations; no hardware dependency in rewriter.
Keep first input expression and mode; collapse entire eligible
chain in one pass, remove two IR ops per additional matrix.
No removal of input reads, traps or calls producing x.
Exclude incoming branch entries at every interior instruction;
do not merge runtime matrices or different modes. Relocate
body counts and global branch targets. Original and rewritten
IR independently verified by GFNI emitter; no default promotion.
Local JS equivalent formula vs independent parity oracle:
8192 full-u64 cases PASS; this is not a native rewriter test.
test_gfni_compose.py gates 3072 paired cases across 128 chains
per mode, independent basis-vector composition oracle, four
changed and four exact fallback programs, native/Stage0 equality,
idempotence, short input and effect ordering. Diagnostics 10k
trips, 31 randomized samples per path. No general matrix
recurrence, independent frozen acceptance or recovery change.

Forty-fifth and forty-sixth slices accepted:
95d99bdae16d5fc882939b0f93bb3891e9ead989, run 48530167957,
GCC/Clang SUCCESS normal/sanitized Stage0. Each config
7900 source pairs, seven programs, 26 rejects, nine legacy
identities; 3072 composition pairs, four changed/four fallbacks.
Parser self-rebuild 27888 B SHA256
596a482b3b2594fbf245c0d128b06566948143b777ba1f02c7824b5d8bb7608e.
Normal Xeon 6975P-C 10k median ns base/compose:
GCC auto 207429/200623, scalar 1553812/865866;
Clang auto 207994/204917, scalar 1559755/861448.
ELF auto 776/656 B, scalar 656/568 B.
No independent frozen acceptance.

## Forty-seventh slice candidate: constant GFNI matrix power

rewrite_gfni_power.stc targets the exact verified main-body
13-op loop i<n; x=gfni8(x,literal_matrix); i=i+1 (or scalar
gfnis8 mode). Distinct counter, bound, accumulator, no interior
incoming branch, unit step, literal matrix, original effects
outside loop preserved. Guard zero-trip, replace counter with
k=n-i, precompute 64 powers M^(2^j) in rewriter using exact
packed-row squaring, apply only selected powers at runtime,
shift remaining count by one, early exit when zero, restore
counter to original n. Wrapping unsigned semantics, maximum
64 selected matrix transforms, no runtime matrix squaring.
No new helper, allocation, or source grammar. Both input and
output independently verify with GFNI emitter. Only main body
because shift IR currently restricted. Each replacement is
1098 IR ops vs 13 (+1085), conservatively retain original
loop when 8191 global limit would be exceeded. Significant
code-size tradeoff; small-trip workloads may regress. No
automatic profitability selection or default promotion.
test_gfni_power.py compares Stage0 and native rewriter bytes,
independent column-vector powering and iterative parity,
800 bounded pairs, 560 huge cases, four changed programs,
five exact fallbacks, seven-of-eight expansion capacity,
short input and idempotence. Normal and sanitized Stage0
gate plus 31 randomized samples at 100/100000 trips, both
hardware-auto and scalar modes. No benchmark results claimed
before exact CI. Runtime matrix powers/general recurrence
and independent frozen five-rival acceptance remain open.

Forty-seventh slice accepted: 9876139fd8ee6f17e2a634298e2190fd9f553101,
run 48533775786, GCC/Clang SUCCESS normal/sanitized Stage0.
Each configuration 800 bounded pairs, 560 huge cases, four changed,
five exact fallbacks, one capacity case. Normal 100k median ns
base/power: GCC Xeon 6975P-C auto 560382/165406, scalar
7018951/188700; Clang EPYC 9V74 auto 501701/218307,
scalar 6462300/245527. ELF auto 752/15480 B and scalar
664/13376 B. Code-size regression significant. No default
promotion or frozen independent acceptance.

## Forty-eighth slice candidate: compact repeated-square matrix stages

rewrite_gfni_power_compact.stc preserves exact admitted loop pattern,
zero-trip guard, counter restoration, full u64 count, modes and
branch exclusion of accepted power pass. At compilation, collect
M^(2^j) until the first exact repeated full 64-bit packed matrix
or 64 distinct powers. Squaring is deterministic: a repeated power
implies the subsequent sequence repeats with the same period.
Emit only distinct stages, each retaining its bit test, guarded
matrix application, remaining-count shift and early zero exit.
If a cycle was found, append a backward branch to its first stage;
otherwise all 64 stages suffice. Runtime still visits at most
64 stages and performs popcount(k) matrix transforms. No truncated
period assumption, no hash collision, no exponent-specific answer
table. Rewriter uses bounded pooled powers, per-loop bases/stages/
cycle metadata and exact expansion accounting 17*s-3+(has_cycle).
For identity s=1, expansion is 15 rather than 1085 IR ops.
No new source syntax or runtime allocation. Original and transformed
IR must independently verify. No change to previous unrolled pass.
Test independent column-vector repeat detection, exact output length,
800 bounded three-way pairs, 560 huge pairs against unrolled/compact,
short-input and control-flow fixtures, all eight identity expansions
fit, full 8191-op module retains original, Stage0/native rewriter
equality and idempotence. Diagnostics compare original/unrolled/
compact on 100 and 100000 trips, both modes, 31 randomized samples.
Not a profitability decision; measure code-size and runtime before
promotion. Runtime-matrix power, general matrix recurrence and
independent frozen acceptance remain open.

Forty-eighth slice accepted: 7cf338c14d7fcc611e0bc22d69a1c466cee24b16,
run 48536890836 GCC/Clang SUCCESS normal/sanitized Stage0.
Each config 800 bounded triples, 560 huge pairs, four changed,
five exact fallbacks, two capacity cases. Normal 100k median ns
base/unrolled/compact: GCC Xeon 6975P-C auto 542686/158162/155747,
scalar 7020748/170851/165760; Clang EPYC 7763 auto
7343589/284842/284861, scalar 7330805/289781/286876.
ELF auto 752/15480/1104 B; scalar 664/13376/984 B.
No default promotion or frozen independent acceptance.

## Forty-ninth slice candidate: exact special GF2 matrix powers

rewrite_gfni_special.stc independently derives from compact loop
matcher. For positive k=n-i and literal packed matrix M, compute
M^2 exactly at compile time using the accepted row algorithm.
Classify M=I, M^2=M, or M^2=I (in that order).
Identity: eliminate every matrix application; preserve x.
Idempotent: apply M once for any positive exponent.
Involution: apply M only when k mod 2=1. All cases restore
i=n; zero-trip guard retains original x/i. No approximation,
no small-order assumption for other matrices, no runtime
matrix squaring or changes to array/allocation behavior.
Replacement counts 6/10/18 versus original 13 IR ops.
Involution requires five available IR slots, conservatively
budgeted without crediting earlier shrinkage. Original and
transformed IR must pass GFNI emitter; all other matrices
and functions retain original IR. Main-only inherited matcher,
no new opcode/grammar, no pipeline default change.
test_gfni_special.py constructs independent block projections
and involutions and classifies via column-vector squaring.
Compares original, accepted compact and candidate native results
for bounded trips; huge trips use independent exponentiation and
compact comparison. Checks exact IR count, smaller ELF than
compact, short input, arbitrary non-special fallback, nested
control, capacity-full shrink versus rejected expansion, interior
entry, Stage0/native rewriter equality, idempotence. Benchmarks
identity/zero/bit-reversal in both modes with 31 randomized
process-wall samples, 100k trips. No independent frozen credit.

Forty-ninth slice accepted: 887dcce8b4c99938e593556520237e5272e9e129,
run 48538818876 GCC/Clang SUCCESS normal/sanitized Stage0.
Each config 74 matrices, 1332 bounded triples, 888 huge pairs,
40 non-special cases, seven programs, four capacity/entry cases.
Both normal hosts EPYC 7763 (GFNI absent). Clang normal auto
100k median ns base/compact/special: identity 7354391/290641/287865,
idempotent 7413160/286343/293967, involution 7341477/287865/291181.
ELF 752/872/544, 736/856/720, 752/1104/792 bytes respectively.
Special wins versus original; not consistently faster than compact.
No default promotion or independent frozen acceptance.

## Fiftieth slice candidate: bounded eventual matrix-power period

rewrite_gfni_period.stc independently uses admitted exact main-body
13-op constant matrix loop matcher. Compute consecutive full matrices
I,M,M^2,...,M^16 at compile time; accept only an exact first repeat
M^(mu+lambda)=M^mu with 3<=mu+lambda<=16. Determinism of multiplication
implies all future powers repeat with that period, including singular
matrices with transient prefix. Exclude the already-covered three
special classes (first repeat by 2). For positive k=n-i, replace k
by k if k<mu, otherwise mu+(k-mu)%lambda. Nonzero lambda, guarded
subtraction, residual in [0,15]. Execute only residual transforms,
restore i=n, preserve zero trip, mode and external effects. No new
locals, functions, runtime tables or allocation. Replacement 36 IR
ops (+23), exact conservative global capacity gate; unknown period,
runtime matrix, function body, interior entry and effects retain original.
Both original and transformed IR independently verify. No universal
period<=16 assumption, no approximate lookup or input-answer caching.
Local equivalent mathematical model: 6144 cases across 512 matrix
instances, mixed transient period (1,15) confirmed, PASS. Not native CI.
test_gfni_period.py uses independent column oracle, permutations,
nilpotent and mixed matrices, exact first repeat at 16, bounded and
huge unsigned counts, Stage0/native equality, idempotence, control
and capacity fallbacks. 31 randomized samples on 100k trips compare
original/compact/period for both modes, including order-15 and
nilpotent cases. No claim of speed over compact before measured.
No default driver, canonical main, recovery or frozen ledger change.

## Fifty-first slice candidate: stack-free binary assignment

emit_bootstrap_regexpr.stc independently extends accepted GFNI emitter.
Match verified complete statement LOAD a, LOAD b, ADD/SUB/MUL/XOR,
STORE c, beginning at zero expression depth. Preserve original IR
validation, local initialization, mutable destination and branch
target checks. Interior ops cannot be branch targets under existing
empty-stack contract. Emit MOV RAX, a; ALU RAX,b; MOV c,RAX using
existing register homes R13-R15 in main or RBP-relative stack homes
(including positive parameter displacement) in functions. RAX is
scratch; RBX feature cache and R12 array base remain untouched.
No expression PUSH/POP; alias cases safe because both reads precede
destination write. Fixed 8-byte blocks, 24 bytes instead of 32;
skip old arithmetic emission and relocate following offsets by 8.
Keep prior GFNI/CLMUL, LEA, immediate and all other encodings intact
outside matched statements. No new opcode, syntax, global allocation,
or full register-only expression claim. Memory-resident locals still
require memory operations. Source size 15490 bytes within 16KiB.
test_bootstrap_regexpr.py gates 1792 paired alias/operand cases,
196 function cases and exact independent instruction bytes, 154
mixed/random/effect cases, two malformed IR rejects, three legacy
ELF identities, Stage0/Stage2/Stage3 equality, and four randomized
100k-trip diagnostics (31 samples each). No measured speedup or
default promotion before CI. Dedicated new workflow avoids rerunning
all prior GF2 gates at this SHA; previous period run tracked separately.
No frozen five-rival acceptance or main/recovery change.

Fifty-first slice accepted: 3c3187ef7aadd1c51ec38004c54467d45dac906e, run 48541410688,
GCC/Clang normal and sanitized Stage0 SUCCESS. Per configuration:
1792 alias pairs, 196 function cases, 154 programs, 2 rejects.
Self-rebuild 36560 B SHA256 1e03c82a96418ce6437ead3f6a9fa27fa22f1883b377e3dee8e187ac180a23ef.
Normal 100k median ns old/new (ADD/SUB/MUL/XOR):
GCC Xeon 6975P-C 497617/443879,493962/444852,470515/444520,492626/444353;
Clang EPYC 9V45 379081/329677,386873/331630,378100/335546,407394/349797.
ELF 552/544 B. No frozen credit.

## Fifty-second isolated candidate: left-fold register chains

Generalize stack-free binary assignment to complete zero-depth
LOAD a (LOAD b ALU)+ STORE c statements. Walk backwards from
verified STORE, match only LOAD and op2..5, and require zero-depth
boundary at the first load. No partial fusion or reordered reads.
RAX accumulator, existing homes; RBX/R12 and ABI untouched.
Exactly 8 bytes eliminated per ALU (one per chain already eliminated
in the parent for length 1). Interior targets prohibited by original
empty-stack verifier; adjust cumulative size and STORE offset once.
Other source and emitter paths unchanged. Independent native oracle,
function opcode bytes, long random chains, loop/feature/array coexistence,
legacy fallback and invalid targets; randomized process-wall diagnostics.
Separate branch avoids concurrent automation writes. Hosted gate pending.
No default promotion, full register allocation or frozen 5x credit.

Fifty-second slice accepted: 56e42870c7103c44de0f993ee7901222d6e9dd60, run 48543030783,
jobs 149139799181 and 149139799546, GCC/Clang normal and
ASan/UBSan Stage0 SUCCESS. Each configuration: 7168 alias,
49 function, 128 random chains, 147 mixed ISA/loop,
4 byte-identical fallbacks, 3 malformed rejects.
Self-rebuild 36784 B, SHA256
c36ff116aa04857200fbeb70a42916f04d103eb684c5b8adf1836c1fb340e127.
Normal process-wall 100k median ns parent/candidate width 2/4/8/16:
GCC EPYC 9V45: 422428/376721, 502868/404031,
633362/473534, 909573/623127.
Clang Xeon 6973P-C: 597834/494741, 953772/557141,
1365223/634767, 2627126/833335.
ELF parent/candidate 568/552,600/568,664/600,792/664 B.
Raw 31 samples, MAD, P95 and P99 in exact job logs.
Sanitized GCC width 8 has worse tail latency despite improved median.
This is restricted left-fold fusion; general allocator, complete self-host,
independent five-rival 5x acceptance remain NOT_RUN. No default promotion.

## Fifty-third candidate: pure right-fold register chains

Match complete depth-zero LOAD^(n+1) ALU^n STORE, n>=2.
Allow innermost ADD/SUB/MUL/XOR; every outer operator must
be commutative ADD/MUL/XOR under u64 wrapping. After validation,
permute only pure initialized local-load operands: first the inner
pair in original order, then outer operands inside-out. Keep code,
branch boundaries, local use counts and store target unchanged.
The existing RAX register-chain emission and 8-byte size accounting
eliminate all expression stack transfers. No new scratch registers,
no reorder of calls, input, array accesses, traps or subtraction.
At most 63 ALUs under existing depth limit. No generalized DAG,
ABI change, default promotion, or frozen acceptance. Native gate
checks 6804 aliases, function bytes, random chains, mixed ISA,
exact fallbacks, invalid targets and randomized process-wall samples.
Source 16384 B, within pinned 16 KiB parser capacity.

Fifty-third slice accepted: c5629b9c8dcc733814697f394bc298b8923980a3, run 48544222373,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration:
6804 alias, 49 function, 128 random chains, 147 mixed ISA/loop,
10 byte-identical fallbacks and 3 malformed rejects.
Self-rebuild 38632 B SHA256
ac0a5bff404c130fdc7c8f48353c2dd69cb78fa22af9e787ecece70944fd00fb.
Normal 100k median ns parent/candidate width 2/4/8/16:
GCC Xeon 6975P-C 551876/472826,683738/520817,890836/627064,1373630/852556;
Clang EPYC 9V74 443625/397887,521670/445026,677891/510924,1001368/664621.
ELF 568/552,600/568,664/600,792/664 B. Raw samples in jobs.
Clang normal width2 P99 and sanitized width8 P99 regressions observed.
No default promotion or independent frozen credit.

## Fifty-fourth candidate: opt-in 64 KiB frontend source positions

The regfold emitter reaches the existing 16384-byte lexer/driver limit.
Separate wide-source lexer and parser retain all token formats, identifier,
IR, symbol, stack, and array limits. Raise only byte count and checked
position/length ceiling to 65536; subtraction after range check prevents
wraparound. Existing pinned driver, component hashes and defaults unchanged.
Test Stage0/native rebuild identity, 128 legacy streams, exact 16KiB and
64KiB position edges, >16KiB non-padding programs, malformed/truncated
frames, overflowed/overlapping token positions, 8192-token cap and
31-sample unchanged-input lexer diagnostics. No claim of increased IR
or token capacity, wide-source pinned CLI, full self-host, or 5x acceptance.

Fifty-fourth slice accepted: 7dfbaeaaf17505b8bcf9dc0bc07506d65a45af01, run 48544674306,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration:
128 legacy streams, 12 boundary positions, 12 native outputs, 13 rejects.
Wide lexer 4576 B SHA256 d405feee453776fc3002e78bb97501f5f78fc42ec4a5764de62e52f2ece6dd28.
Wide parser 25984 B SHA256 da5e3715d63fca697dcb35ad136b26ff6c02e639d8606ca54d96ef04a6e280dc.
Normal 16033-byte lexer median ns old/new GCC 4176261/4188145,
Clang 3233415/3225401. Raw tail metrics in exact logs; no speed claim.

## Fifty-fifth candidate: pinned 64 KiB Python-free CLI

Separate wide-source driver with the exact accepted lexer and parser hashes,
unchanged emitter hash, snapshot/exclusive publication and failure guards.
Raise only source snapshot/length ceiling. Original CLI and pins unchanged.
Rebuild all three components with the wide driver, verify byte identity,
remove Stage2, execute Stage3 at 16KiB/64KiB edges and >16KiB native programs,
rebuild padded regfold source, reject overcapacity, damaged pins and
occupied output; require exclusive competing-writer behavior and cleanup.
No Stage0 or Python invoked by the driver, no single-native-executable claim.
31 samples on unchanged 16033-byte input; frozen independent gate untouched.

Fifty-fifth slice accepted: e38cd0c5b271d7fa1f6afd746b37aac5477144c0, run 48545026540,
GCC/Clang normal and ASan/UBSan SUCCESS. Each configuration:
3 byte-identical pinned components, 22 programs, 11 rejects and
exclusive output race. Normal old/wide CLI median ns on 16033 B:
GCC 55167404/55231042; Clang 50418927/50416246.
No frozen independent credit or native single executable.

## Fifty-sixth candidate: packed raw-source lexer framing

Opt-in lexer uses little-endian u64 length followed by ceil(n/8)
raw words, final zero padding. Read one word per eight source bytes;
extract bytes in original order, reject nonzero unused tail bytes.
Preserve lexer classification, token positions, identifier intern table,
64 KiB source and existing parser limits. Like the original frame reader,
extra trailing whole words are outside the admitted framing contract.
Do not change pinned CLI before exact native hash acceptance.
Gate differential old/new/Stage0/rebuilt lexer bytes for 2048 byte lanes,
270 streams, seven malformed frames, 12 native execution cases,
self-rebuild equality and 31-sample wall time at three source sizes.
No default promotion or frozen acceptance.

Fifty-sixth slice accepted: 35c61313ece1f1ad201a85c75f25699ab6591865, run 48546094409,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration:
2048 byte lanes, 270 streams, 7 rejects, 12 native execution cases.
Packed lexer 4776 B SHA256 e5324984b2bccbcf567cc3bc22053025dea22557d4a996128275ca0088c9d898.
Normal 65536-byte lexer medians old/packed ns GCC 26944457/5282676,
Clang 12709431/3174671. Raw 31 samples and tail metrics in exact logs.
Independent frozen credit remains zero for this slice.

## Fifty-seventh candidate: packed source pinned CLI

Separate driver pins accepted packed lexer and unchanged wide parser/emitter.
Bash emits exactly eight header bytes from printable octal escapes,
copies private source snapshot verbatim and pads at most seven zero bytes.
No per-source-byte od/awk expansion. Preserve hash checks, resource limits,
private workspace, exclusive publication and cleanup. Verify every padding
residue, 64 KiB cap, native programs, malformed sources, custody/race,
three component rebuild identities, and full CLI diagnostics against
accepted expanded wide CLI with identical parser/emitter and inputs.
No default promotion or frozen independent credit.

Fifty-seventh slice accepted: 384ba148c34eba440f2739c024cc5ee3354c470e, run 48546455278,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration:
3 byte-identical components, 38 native programs, 11 rejects, exclusive race.
Normal old/packed CLI median ns 65536 B: AMD EPYC 7763 GCC
208588214/37599162; Intel Xeon 6975P-C Clang 143879581/24887187.
Small input P99 regressions possible. No default promotion or frozen credit.

## Fifty-eighth candidate: exact hash-indexed identifier interning

Replace linear scans of long identifier pairs with zero-initialized
4096-slot open addressing at <=50% load, preserving 2048 unique cap,
first-seen numerical IDs and exact two-u64 equality. Slot stores id+1,
0 means empty. Multiplicative hash is only an index; collisions probe
with wraparound, never substitute hash equality for symbol equality.
At least 2048 slots always empty, so termination follows from invariant.
Adds 32768 bytes of zero-initialized table memory. Adversarial collisions
may remain quadratic; no worst-case constant-time claim. Original packed
lexer/CLI unchanged. Test exact legacy and independent symbol streams,
capacity, deliberate bucket-0/4095 collisions, byte lanes, native source,
Stage0/rebuild equality and randomized 31-sample wall-time diagnostics.
No new language syntax or frozen independent credit.

Fifty-eighth slice accepted: 2bf01d4e7d68ec76a126ccb751b4c3c996624742,
run 48547341388, GCC/Clang normal and ASan/UBSan SUCCESS.
Each configuration: 143 symbol streams, 2048 byte lanes, 64 native cases,
exact collision/capacity oracle, malformed frame and legacy checks.
Rebuilt lexer 5128 B, SHA256
414da09b4596d43dffb3fb66f9a64a12e309be3b8fb219e9a3f48c3b6b52456f.
Normal median ns linear/hash, fixtures small/512/2048/repeat/collision:
GCC AMD EPYC 7763 325336/350834,3204932/2189009,
21099503/7709785,14745113/7697402,682051/696027.
Clang AMD EPYC 9V45 176675/195162,2202778/1630482,
12680278/5814627,9540446/5636580,430625/437985.
Small and collision median regressions; GCC collision P99 regression.
No automatic promotion, new CLI integration, or frozen independent credit.
See V117_RIVAL_CPU_SNAPSHOT.md for separate historical five-rival data.

## Fifty-ninth candidate: adaptive identifier interning and independent rival gate

At fewer than 32 distinct long identifiers, scan the existing keys; at
32, populate the hash table once before next lookup, then use exact
collision-checked probing. Preserve first-seen IDs and existing limits.
Test threshold edges, capacity and collisions, native self-rebuild and
legacy byte identity. Keep parent timings diagnostic only.
New bounded long-identifier-stream reference suite compiles independent
C17/C++20/Rust implementations using all five rival toolchains. Same
packed input and token output, 31 randomized measured process launches
plus five warmups per engine. Report ratio to minimum rival median,
individual lead and 5x criterion; no frozen credit. This is not a full
lexer grammar benchmark or a compile-time comparison.
See PERFORMANCE_ACCEPTANCE.md for the governing rule.

Fifty-ninth slice correctness accepted: d570193421ee64260df59b3ffed1fb432854a2d6, run 48548123684,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration:
150 symbol streams, 2048 byte lanes, 64 native cases, threshold and
capacity/collision checks. Rebuilt lexer 6048 B SHA256
7ab8be6a57940152c89eec3d7af50a95affa0963352cdb59a19254324a379679.
Independent scoped five-rival benchmark (normal jobs only), both hosts
Intel Xeon 6975P-C, GCC 13.3, Clang 18.1.3, rustc 1.98:
fixture / GCC-bootstrap ratio / Clang-bootstrap ratio, minimum rival:
0 (empty calibration) 2.14376 / 2.16414
1 2.10538 / 2.14466
8 1.86369 / 1.79988
31 1.46549 / 1.41458
32 1.45175 / 1.39595
33 1.39553 / 1.40605
128 0.76486 / 0.76071
512 0.28489 / 0.29342
1024 0.17016 / 0.17102
2048 0.10626 / 0.10457
repeat 0.10526 / 0.10529
collision 0.89610 / 0.92301
mixed 0.10789 / 0.10761.
Including empty: 12/26 independent wins; excluding empty calibration:
10/24 wins, 0/24 at 5x, 14/24 losses. No general lexer or frozen
acceptance, no AMD measurement for this exact candidate. Native CI
success is correctness, NOT a performance gate pass. No promotion.
Internal small-case parent timing is diagnostic only.
Recovery priority: reduce per-u64 read/write syscalls; source inspection
shows 4 write64 per token record and per-word input64. This is a
hypothesis requiring syscall profiling and a semantics-preserving
opt-in record/buffer implementation, not an already measured cause.
Frozen ledger stays 292/2700; no main changes.

## Sixtieth candidate: opt-in four-word blocking record writes

Separate native module emitter: validate original IR first; mark all
main branch destinations; group four writes only when intervening
operations are pure nontrapping constants, initialized loads, ADD/SUB/
MUL/XOR. Any target or other opcode resets grouping. Leave first three
values on expression stack; final block reverses four words, issues one
32-byte write and requires exact byte count, then restores stack.
No branch targets within the group. Recompute all main offsets and ELF
length; no function or original emitter changes. Valid blocking private
streams only; arbitrary nonblocking/short-write partial-output behavior
is not equivalent to four independent writes. Do not promote generally.
Three token-record groups in adaptive lexer; exact byte-output oracles,
branch, effect, trap, malformed IR and native rebuild checks. Independent
same 13-fixture five-rival benchmark uses actual coalesced native binary;
zero performance credit for internal timings, no frozen ledger changes.

Sixtieth slice correctness accepted: f632d50b3358f7ea7c569cc6e7ed4b73afe414fb, run 48549166653,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration:
784 arithmetic/output oracle cases, 3 branch entries, 5 effect fallbacks,
5 loop cases, 2 malformed rejects, 2187 lexer differential cases.
Self-rebuilt emitter 18840 B SHA256
5ddc5df7793bc445af8b559d8c7ceae734574b68f3a97a7f8ade70ff9e26a66c.
Independent scoped five-rival benchmark (normal only), both Intel Xeon
6975P-C; minimum-rival/candidate ratios GCC/Clang bootstrap:
0 (empty calibration) 2.11508 / 2.20935
1 2.09993 / 2.13003
8 1.86447 / 2.00445
31 1.71814 / 1.64661
32 1.59494 / 1.69671
33 1.58255 / 1.56267
128 1.07388 / 1.05109
512 0.46663 / 0.44797
1024 0.27661 / 0.27107
2048 0.17236 / 0.17029
repeat 0.17298 / 0.16735
collision 1.08041 / 1.15980
mixed 0.17528 / 0.17340.
Excluding empty calibration: 14/24 independent leads, 0/24 at 5x,
10/24 losses. Two new passing workload types (128 and collision)
on both runners vs prior diagnostic; different hosted runs, no causal
speedup claim from cross-run absolute times. No AMD measurement.
No general I/O or default promotion, no frozen ledger change.
Blocking private record contract only. Next: bounded bulk input/output
with exact error-prefix semantics, not general syscall reordering.

## Sixty-first candidate: bounded private-stream native buffered I/O

Separate emitter keeps original validation and fixed instruction sizes;
append audited relocation-free 192-byte x86-64 runtime, reserve 8192
additional arena bytes (two 4096-byte buffers), initialize r13/r14/r15/rbx.
Input helper retains incomplete word bytes and retries EINTR, output helper
flushes on full buffer, normal exit and read/mod/array failure, retries
positive short writes/EINTR; errors report exit 74. Main/branch/function
layout remains fixed except added mmap/init and appended helper. Existing
Stage0, module emitter and batch candidate untouched. Private finite
blocking streams only; read-ahead/flush timing and partial-failure semantics
are not general interactive/nonblocking I/O equivalence. Test exact byte
assembly, native rebuild, boundaries, fragmented pipe, truncation/error
prefix, /dev/full, and actual adaptive lexer with five independent rivals.
No frozen credit, no default promotion.

Sixty-first slice correctness accepted: 268c914ece5dab65034686442b39b64d1b70e28e, run 48550673993,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration:
41 boundary/truncation cases, fragmented private pipe, six trap/effect
cases, /dev/full, two invalid IR rejects, 2201 lexer differential cases.
Independent assembly-byte/no-relocation and self-rebuild checks pass.
Self-rebuilt emitter 21232 B SHA256
66925a7334dd51e58ccee8adbd66bda08e5d58e2fbb87a09e7b3be79bd674cfb.
Independent five-rival scoped process benchmark, normal only; both hosts
Intel Xeon 6975P-C. Minimum-rival/candidate ratios GCC/Clang bootstrap:
0 (empty calibration) 2.08733 / 2.08847
1 2.10686 / 2.10770
8 2.07660 / 2.09508
31 1.90528 / 1.96390
32 1.89469 / 1.95261
33 1.82136 / 1.75365
128 1.55487 / 1.52409
512 0.95386 / 0.95233
1024 0.64007 / 0.64071
2048 0.44783 / 0.44889
repeat 0.45265 / 0.44747
collision 1.53014 / 1.55704
mixed 0.45600 / 0.45646.
Excluding empty: 14/24 independent leads, 0/24 at 5x, 10/24 losses.
No new independent lead vs slice 60; no additional performance acceptance.
2048 case still needs about 2.23x improvement to match the fastest rival,
about 11.16x to reach 5x. No AMD evidence for this exact candidate.
Different hosted runs are not causal paired internal speedup evidence.
Private finite blocking streams only; no default/general I/O promotion.
Frozen V117 remains 292/2700. Next priority: register-resident lexer,
lower constant modulo and classification overhead; measure before claims.

## Sixty-second candidate: guarded power-of-two remainder and nibble classifier

Separate buffered emitter after original validation: only main op24 with
immediately preceding literal 1..2^32 power-of-two, remove literal slot
and use pop rax / and eax, imm32 / push rax / nop. Zero-extension is exact
for all admitted masks; zero, dynamic, nonpower and wider divisors retain
original trap-capable path. Update all main offsets and ELF size; function
bodies unchanged. No branch can enter literal inside live expression.
Separate lexer replaces ASCII classify call with eight packed 64-bit nibble
constants, exact original classes, sentinel 256 unchanged. Same long-id
intern algorithm, framing and bounded stream contract. Full native oracle,
branch relocation, byte lanes and contexts, self-rebuild, all prior private
I/O checks and five-rival process benchmark. No frozen credit or promotion.

First exact b87a146a: Clang normal passed native rebuild, 41 I/O cases,
583 modulo and five branch cases; parser rejected dynamic shift in lexer.
Correction: expand packed 64-bit nibble constants into a 128-entry u64
classification table once using immediate shifts; direct lookup per ASCII
byte. Additional 1024 bytes arena. No grammar extension or acceptance
credit from the failed initial run; new exact workflow required.

Sixty-second slice correctness accepted: 789f7f295809be818951dee84653dc2836f1bc1e, run 48553827673,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration: 583 mask
cases, five branch cases, 41 boundary cases, 3737 lexer differential
cases, previous trap/pipe/sink guards. Emitter 22240 B SHA256
efeed276d7c6755ed875750ff4c27c058c061693c7bbe6e835ea760c3a538418.
Both normal hosts AMD EPYC 9V45. Fastest-rival ratios GCC/Clang:
1 2.63512/2.56472; 8 2.58061/2.58646; 31 2.50111/2.51244;
32 2.51609/2.44842; 33 2.25105/2.25402; 128 2.03984/2.06507;
512 1.50661/1.49057; 1024 1.13316/1.13300; 2048 0.81628/0.79488;
repeat 0.81130/0.78659; collision 2.15377/2.09560;
mixed 0.82006/0.81760. Excluding empty calibration: 18/24 leads,
0/24 fivefold. Prior slice used Intel; no paired causal speedup claim.
No frozen credit or promotion.

## Sixty-third candidate: buffered register homes and compact I/O calls

After original IR validation, choose up to three main locals by static
load/declare/store frequency (stable lower-index tie break), assign r8,
r9, r10. Existing private I/O helpers, syscall ABI, pure module
functions and trap blocks preserve these registers; mmap initialization
precedes main locals. Function homes stay stack-based. Keep original
frame and instruction slot widths for local operations; remove 40 NOP
bytes from each main read/write call and recompute branch/ELF offsets.
Test previous full oracle suite and additional multi-local call/loop
fixtures, exact slot size, native rebuild, independent five-rival
benchmark. No general I/O promotion or frozen credit.

Sixty-third slice correctness accepted: a3ecb27ef2ffc1d17127c3ee74c134d6df936267, run 48554590119,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration 35 register
home cases, 3737 lexer streams, 583 modulo cases and inherited I/O guards.
Emitter 19232 B SHA256 a7b9826726d3ae51d3f49572398f150ae2ea42e42d3afaafbe3db7d1499e9978.
Fastest-rival ratios AMD EPYC 9V74 GCC / Intel Xeon 6975P-C Clang:
1 2.11438/2.09719; 8 2.15455/2.07615; 31 2.03170/1.94663;
32 2.06254/2.02256; 33 1.83595/1.81135; 128 1.69057/1.59951;
512 1.26339/1.11055; 1024 0.93859/0.80441; 2048 0.67308/0.57886;
repeat 0.67750/0.57424; collision 1.74993/1.60818;
mixed 0.68246/0.59427. Excluding empty 16/24 leads, 0/24 fivefold.
Different CPUs from slice 62; no causal comparison or frozen credit.

## Sixty-fourth candidate: guarded direct assignment ALU

After full validated IR and home assignment, match main zero-depth
LOAD local, LOAD local or signed-32 CONST, ADD/SUB/MUL/XOR, STORE local.
No calls, array effects, shifts, traps or interior branch entry; no
reordering of subtraction. Emit RAX load, native ALU with memory/register
or immediate RHS, and RAX store; remove one 8-byte slot. A same-home
assignment with signed-32 constant becomes a single direct register
instruction, removing three slots. Preserve exact u64 wrap and aliasing.
All other patterns remain exact prior emission. Relocate main branches
and runtime calls. Test aliasing, signed immediate bounds, fallback,
prior native/rebuild checks and independent fastest-rival benchmark.
No default or frozen acceptance.

Sixty-fourth slice correctness accepted: 61f7e6ddd3c3505a6c07bfdb1c283854961d6233, run 48555364279,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration 5880 direct
assignment independent cases, savings 0/8/24 bytes, 3737 lexer streams,
35 home cases, 583 modulo and five branch cases, inherited I/O guards.
Self-rebuilt emitter 23568 B SHA256
3e4708f531ffed556b7876cfe9c17ea586b797290c47b9fa367c23899083d23b.
Fastest-rival ratios Intel Xeon 6975P-C GCC / AMD EPYC 9V74 Clang:
1 2.16593/2.10545; 8 2.10054/2.13971; 31 1.95892/2.08576;
32 1.92086/2.08272; 33 1.91491/1.90563; 128 1.66807/1.73706;
512 1.11539/1.27340; 1024 0.80183/0.95305; 2048 0.58249/0.68168;
repeat 0.57819/0.68555; collision 1.67811/1.80051;
mixed 0.59304/0.69692. Excluding empty: 16/24 leads, 0/24 fivefold.
No additional independent lead or frozen acceptance. Same CPU model
as previous for each vendor, but different hosted runs; no paired
causal speedup claim. Emitter grows by 4336 B; no default promotion.
Next: extend guarded stack-free expression lowering to complete pure
local arithmetic trees and comparisons, or reduce byte-loop overhead;
test exact independent rivals before acceptance.

## Sixty-fifth candidate: guarded direct unsigned comparison

After existing validation and assignment fusion, match main zero-depth
two pure scalar operands (initialized local or sign-extended imm32),
comparison op12/13/14 and conditional branch op15. Load first operand
into RAX, compare directly against memory/register/imm32, then emit
inverse condition rel32 Jcc. No stack push/pop or intervening flag
clobber; preserve operand order and unsigned less-than. The comparison
IR slot remains zero bytes; shorten Jcc from 16 to 8 bytes and relocate
all branch destinations and private runtime calls. Existing expression,
wide constant, call, array and trap fallbacks unchanged. Exact previous
test suite plus independent unsigned comparison oracle, all immediate
bounds, aliases, branch offsets and five-rival process benchmark.
No general I/O/default promotion or frozen acceptance.

Sixty-fifth slice correctness accepted: 44436da294e94ed320d1b730038670019cf58790, run 48556333599,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration 5292
unsigned comparison oracle cases, 5880 direct ALU cases, 3737 lexer
streams and inherited guards. Emitter 25288 B SHA256
1fc8cd239d1d60f432309bc83847f1964129aede217ba1fec266d79b6701ccd4.
Fastest-rival ratios AMD EPYC 9V74 GCC / Intel Xeon 6975P-C Clang:
1 2.10117/2.12060; 8 2.10061/2.15797; 31 2.07727/1.98619;
32 2.10159/2.08406; 33 1.90857/1.88425; 128 1.80280/1.74059;
512 1.49622/1.26339; 1024 1.21233/0.96326; 2048 0.93789/0.69490;
repeat 0.94013/0.69030; collision 1.82527/1.72698;
mixed 0.92807/0.70427. Excluding empty 17/24 leads, 0/24 fivefold.
Separate hosted runs; no causal paired speedup or frozen credit.

## Sixty-sixth candidate: guarded left-fold ALU chains with private I/O

After existing validated assignment/comparison fusion, match main
zero-depth pure scalar left folds with at least two ADD/SUB/MUL/XOR
operations and final local STORE. Each operand is initialized local
or sign-extended imm32. Reuse existing native RAX load, direct ALU
and store emission markers; each eliminated ALU slot saves 8 bytes.
No regrouping or operand reordering, no interior branch entry,
nontrapping modulo-2^64 arithmetic only. Reject nonleft folds, wide
immediates, calls, arrays and dynamic I/O from this optimization.
Preserve prior routes, relocate all branches and private runtime calls.
Oracle chains of 2..63 operations, aliases, signed bounds, loop
relocation, exact fallback bytes, full inherited suite, five rivals.
No default promotion or frozen acceptance.

Initial exact 91c6c1b6: both normal jobs reached fallback source
parsing after all chain oracle loops; fixture mixed an unrelated function
and array declaration, rejected by bootstrap parser. No performance
measurement or sanitizer acceptance. Isolate the necessary declarations
per fallback fixture and identify any remaining parser rejection explicitly.

Second exact 8bac9c6c failed at the first fallback fixture `a+(b*c)`:
actual log establishes undeclared `c`, not a declaration ordering issue.
Define c in all fixtures; retain byte-identical fallback assertion and
add 24 independent native fallback outputs including unsigned wrap.
No acceptance from failed runs 48556955129 or 48557239649.

Sixty-sixth slice correctness accepted: 85924abfb92fa9534739023cc9461a3996645b8d, run 48560078384,
GCC/Clang normal and ASan/UBSan SUCCESS. Each configuration: 2016
mixed left-fold native oracle cases (2..63 ALU operations), six exact
fallbacks with 24 independent output cases, five loop cases, 5880
direct assignment, 5292 compare, 3737 lexer streams, inherited guards.
Self-rebuilt emitter 27248 B SHA256
d69c531d668097450392cd0bbcb8f30f2f24c2714e1bb8c604fe5c79cb1d2a5a.
Fastest-rival ratios AMD EPYC 9V74 Clang / Intel Xeon 6975P-C GCC:
1 2.15266/2.13081; 8 2.16235/2.11331; 31 2.08960/2.07683;
32 2.08463/2.04123; 33 1.91378/1.93554; 128 1.79796/1.72331;
512 1.51899/1.28609; 1024 1.21906/0.97262; 2048 0.96250/0.72424;
repeat 0.95924/0.73155; collision 1.81439/1.81628;
mixed 0.96652/0.73977. Excluding empty: 17/24 leads, 0/24 fivefold.
No new independent lead vs slice 65 and no frozen credit. Different
hosted runs are not paired causal evidence. Emitter grows 1960 bytes.
No default promotion. Next: pure scalar shift chains and direct
local writes, or byte-loop specialization, under the same oracle and
five-rival acceptance contract.

## Sixty-seventh candidate: direct constant shifts, local copies and output

Post-validation, zero-depth main LOAD local plus immediate SHL/SHR
and STORE local maps to RAX load/shift/store; same register-home
source/destination maps to one 8-byte native instruction. LOAD local
followed by WRITE uses direct RAX load and call to existing buffered
helper, eliminating stack operations without changing output ordering.
LOAD/STORE local copies use RAX or direct register move; self-copy
removed. No change to array, trap, function or runtime contracts.
All surviving code slots and branch/runtime relocations recomputed.
Inherited tests plus all 64 shift counts, aliases, register/spill
combinations, flush/error prefix and independent five-rival gate.
No default promotion or frozen acceptance.

Initial exact 330d5806: both normal jobs passed native rebuild,
41 boundary, 583 mask, 35 home and assignment oracle loops, but inherited
whole-binary fallback equality failed because the independent local
write now uses direct RAX. Isolate fallback expressions by outputting
`a+0` rather than a direct local. Retain output oracle and separate
all-shift/copy/flush tests. No acceptance from run 48561133083.

Sixty-seventh slice correctness accepted: ffcc997e1c5f8c86b2f3757a51bd2d83f92acd37, run 48561497422,
GCC/Clang normal and ASan/UBSan SUCCESS. Per configuration 5760
shift cases, 175 copies, two flush/error cases, all inherited oracle
suites including 3737 lexer streams. Emitter 31208 B SHA256
777c794e8cb6d64adb4b8d56a0776d937d13286a409743ac64cfd1ea6a5ecc69.
Fastest-rival ratios AMD EPYC 9V74 Clang / Intel Xeon 6975P-C GCC:
1 2.06696/2.09052; 8 2.09830/2.05087; 31 1.99682/2.05640;
32 2.05696/2.00908; 33 1.91312/1.87686; 128 1.80187/1.75340;
512 1.53097/1.28337; 1024 1.24057/0.99752; 2048 0.98054/0.72926;
repeat 1.00292/0.73423; collision 1.85069/1.69079;
mixed 0.98451/0.74940. Excluding empty 18/24 median leads, 0/24
fivefold. AMD repeat lead only 0.29%, not robust promotion evidence.
Separate hosted runs; no causal speedup or frozen credit.

## Sixty-eighth candidate: identifier continuation fast path

Keep exact S67 emitter, runtime, classification, interning and framing.
For an active identifier, map digit class to identifier; on continuation
append directly to high/low word, enforce length 16, advance position
and continue. This avoids general token transition, punctuation,
numeric and error-tail checks on admitted continuation bytes. On
overflow preserve exit 65 and emitted prefix. No bypass of padding,
capacity or finalization. Compare parent, candidate, independent Stage0,
native rebuild, byte/lane/error/grammar oracle. Extend five-rival
benchmark with optional parent binary, randomized interleaved samples
on same runner, raw ns, tails, parent and candidate vs minimum rival.
Only independent minimum-rival ratio is credit; internal timing
diagnostic only. No frozen acceptance or default promotion.

Sixty-eighth slice correctness accepted: 1b7accc8fc661153daf135d08dfc6ad3c6183fec, run 48562185537,
GCC/Clang normal and ASan/UBSan SUCCESS. 7073 four-engine comparisons
per configuration including all identifier lengths/byte values, lane,
valid grammar, capacity, truncation and malformed frames. Rebuilt lexer
4928 B SHA256
4cd8ead59595cec9cff0c3fd7c1e66f1a9c44c48b9ba9dcbf756dff6f77ddbc5.
Same-run randomized paired minimum-rival ratios parent -> candidate:
Intel Xeon Platinum 8573C (GCC):
1 2.14551->2.10213; 8 2.18186->2.21735; 31 2.10149->2.11956;
32 2.13178->2.12899; 33 1.89643->1.91837; 128 1.71431->1.80560;
512 1.24802->1.34073; 1024 0.94802->1.01572; 2048 0.68658->0.78665;
repeat 0.69043->0.78895; collision 1.68693->1.77705;
mixed 0.70728->0.78867.
AMD EPYC 7763 (Clang):
1 2.04028->2.02049; 8 1.99681->1.99141; 31 1.96740->1.97087;
32 1.94522->2.00949; 33 1.81279->1.83521; 128 1.68914->1.73319;
512 1.32910->1.40787; 1024 1.05302->1.13922; 2048 0.80376->0.89507;
repeat 0.79822->0.88535; collision 1.73624->1.75628;
mixed 0.80522->0.89426.
Excluding empty, paired parent 17/24 -> candidate 18/24 median leads,
one new Intel 1024 lead, no lost leads, 0/24 fivefold. Intel new
lead only 1.57%; tails regress on some fixtures (AMD repeat p99
1266107->2274922 ns; Intel 31 p99 383443->1338946 ns).
Raw randomized samples in INTERN_RIVAL_SCORE. No default promotion,
no robust claim from narrow lead, no frozen credit. Next: eliminate
remaining identifier byte-loop overhead or direct mask assignment,
using the paired gate and independent rivals.

## Sixty-ninth candidate: precomputed identifier boundaries

Keep exact S67 emitter and S68 grammar, hash table, framing and
private buffered stream. Cache absolute start+8 and start+16
positions when an identifier begins, and n+1 once for the byte loop.
Continuation checks become pure scalar comparisons rather than
subtraction/comparison per character. In the generic path an
identifier-class byte necessarily starts a new identifier (continuation
already takes the fast path, number->identifier rejects); initialize
head directly to the byte. Preserve overflow and invalid-byte prefix,
padding, sentinel and first-seen interning behavior. Three extra
scalar locals. Compare parent S68 and candidate with Stage0 and native
rebuild, previous complete lexer suite plus explicit all start lanes,
lengths, suffixes and near-64KiB boundaries. Same-run randomized five
independent rivals, raw samples and tails. No frozen credit or default
promotion without independent evidence.

Initial exact d2a46399d89b825760e194b289f1d9b6ed0ce4e9, run 48563784363: GCC normal and sanitized
SUCCESS, Intel Xeon 6975P-C paired 9/12 -> 9/12 leads, zero fivefold;
Clang normal correctness 8568 cases and exact 4760 B rebuild PASS,
but benchmark's Clang -march=native failed with AVX10.1-256 promotion
to AVX10.1-512 under -Werror. Sanitizer step skipped in that job.
No two-host acceptance. Correct only the exact diagnostic: retain
native ISA, -O3, -Wall, -Wextra and -Werror; if the initial Clang/Clang++
build fails solely with the identified feature warning, retry with
-Wno-error=invalid-feature-combination, log both argv and diagnostics,
still require native execution against the independent oracle.
No missing rival, no changed workload, no acceptance for failed build.

Sixty-ninth slice correctness accepted: 004ce9195b1fd91e76d46e8e6bd67bbda8af33d3, run 48564228900,
GCC/Clang normal and ASan/UBSan SUCCESS; 8568 cases each, rebuilt
lexer 4760 B SHA256
2b4ae20fb8c5d8b1d53418e803f174520aea73ef7ceae34d271454fe782df289.
Paired fastest-rival ratios parent -> candidate AMD EPYC 7763 / Intel Xeon 6975P-C:
128 1.72729->1.73250 / 1.80981->1.87287;
512 1.34180->1.47405 / 1.36067->1.44354;
1024 1.15788->1.19877 / 1.09546->1.12859;
2048 0.87674->0.97569 / 0.82420->0.89789;
repeat 0.87577->0.97065 / 0.83037->0.87901;
mixed 0.87181->0.98265 / 0.83142->0.89065.
18/24 ->18/24 leads, zero fivefold; no new wins, some tail regressions.
Both builds succeeded without retry on these hosts. No frozen credit.

## Seventieth candidate: direct scalar masked assignment

Use existing validated powmark recognition for power-of-two constants
1..2^32. Admit zero-depth LOAD local, marked CONST, marked MOD,
STORE local. Direct RAX load, AND EAX immediate, store; same-home
assignment reduces to AND r8d/r9d/r10d immediate (zero extends exactly).
Keep existing literal and MOD size accounting; eliminate two additional
8-byte slots only for same-home. Other modulo/traps and all earlier
routes unchanged. Main-only. All masks, aliases, spill/register,
zero/nonpower/wide fallbacks, branch relocation, previous native and
lexer oracle suites; compare exact S69 lexer with same source under
S67 and S70 emitters on same runner against five independent rivals.
No default promotion or frozen credit.

Seventieth slice correctness accepted: 3842851bac9dcabfae834bb409e3910d045df2b9, run 48564730769,
GCC/Clang normal and ASan/UBSan SUCCESS; each configuration 2394
direct mask cases and four loop cases, inherited full native oracle
suite and 3737 lexer streams. Emitter 33144 B SHA256
44c4abc5953c92c483fd8180e7eacfe650de298c0bbeb4b0c43c1224d5571be4.
Same-run paired fastest-rival ratios parent -> candidate:
Intel Xeon 6975P-C Clang / Intel Xeon Platinum 8573C GCC:
128 1.84705->1.85414 / 1.81460->1.80115;
512 1.40235->1.48831 / 1.43213->1.44994;
1024 1.14664->1.15238 / 1.13961->1.13149;
2048 0.90038->0.90437 / 0.87201->0.88181;
repeat 0.89221->0.88769 / 0.86234->0.85522;
mixed 0.88612->0.88199 / 0.87182->0.87824.
18/24 ->18/24 leads, zero fivefold; no AMD evidence, no new lead,
some tail regressions, emitter grows 1936 B. No default/frozen credit.

## Seventy-first candidate: direct byte classifier and refill cursor

Use S70 emitter for both S69 source and candidate. Expand class table
from 128 to 257 u64 entries, explicitly initialize 128..255 invalid
class 4 and sentinel 256 class 0. Input byte remains word%256, so
table index provably 0..256. Remove per-byte range and sentinel
branches. Replace i%8==0 with absolute nextread cursor initialized
zero and advanced by eight only after each actual packed read.
No reads at EOF, same final word padding/error prefix, exact
65536 limit; 1032 additional arena bytes and one scalar. Preserve
hash/interning and identifier bounds. Inherited 8568 cases plus
refill/truncation/invalid-byte/padding boundary matrix, independent
Stage0 and native rebuild, paired strongest-rival measurements.
No default or frozen acceptance.

Seventy-first slice correctness accepted: d2eba6444cbf633ad0e83205e2e9f3bebcd64580, run 48565456713,
GCC/Clang normal and ASan/UBSan SUCCESS; 9825 cases each; rebuilt
lexer 4840 B SHA256
ba291115c0a06023dc101a72ebd8daedd4803b339eefa5b0a709509bcbb68045.
Paired minimum-rival ratios parent -> candidate:
AMD EPYC 9V74 GCC / AMD EPYC 7763 Clang:
128 1.88695->1.88702 / 1.77005->1.73766;
512 1.61562->1.68466 / 1.51260->1.52712;
1024 1.43111->1.47057 / 1.24475->1.29442;
2048 1.22208->1.26721 / 0.98284->1.04066;
repeat 1.22269->1.26517 / 1.00164->1.03813;
mixed 1.20132->1.28631 / 1.00708->1.05234.
Excluding empty: 23/24 ->24/24 median leads, one new AMD 7763 lead,
zero fivefold. Both hosts AMD; no Intel exact evidence. Tail
regressions (e.g. AMD 9V74 1024 P99 448796->1469170 ns), so no
default promotion; no frozen credit.

## Seventy-second candidate: bounded identifier continuation runs

Keep exact S70 emitter and S71 lexer grammar/arena/framing. After
accepting an identifier continuation, consume additional bytes within
the already-read packed word until min(nextread,n,edge or lim).
Lookahead classification accepts only class 1/2; do not advance the
word or source cursor for delimiters/invalid bytes. Generic next
iteration retains exact transition and error handling. No extra reads,
no bypass of length/padding checks or interning capacity. Separate
head/tail loops, three extra scalar locals. Inherited 9825 four-engine
cases plus delimiter/lane/length matrix and mixed-alphabet oracle.
Same-run candidate and S71 parent against all five independent
references, raw samples and tails. No default or frozen promotion.

Seventy-second slice correctness accepted: 31aa350c9eeb7ea086653410afa26ab76388a8c8, run 48566315526,
GCC/Clang normal and ASan/UBSan SUCCESS; 11169 cases each; rebuilt
lexer 5560 B SHA256
51d7836bc15e66d6cacfeb90c1049bfbb4b2fdde653d9e94be75e19bb1b7e867.
Paired minimum-rival ratios parent -> candidate:
Intel Xeon 6975P-C Clang / Intel Xeon Platinum 8370C GCC:
128 1.84682->1.88003 / 1.74268->1.72136;
512 1.43447->1.57682 / 1.39888->1.48738;
1024 1.21457->1.46496 / 1.15156->1.26956;
2048 0.97736->1.18096 / 0.91811->1.03580;
repeat 0.98943->1.19370 / 0.90436->1.02659;
mixed 0.98702->1.19973 / 0.89433->1.07342.
Excluding empty: 18/24 ->24/24 median leads; six new Intel leads,
zero fivefold. No AMD evidence for this exact, and some tail
regressions (8370C collision P99 924193->1428953 ns).
Lexer grows 720 B. No default promotion or frozen credit.

## Seventy-third candidate: single-predicate identifier class range

Keep exact S70 emitter. Re-encode internal byte classes from
0/1/2/3/4 (blank/identifier/digit/punctuation/invalid) to
3/1/2/4/5. EOF sentinel is blank 3. All packed table constants
are transformed nibble-wise from the previous table; public token
kinds remain 1/2/3 and terminator 0. An active identifier can
accept both continuation classes by one t<3 predicate without
mutating t; inner lookahead needs only 2<kind to stop.
Use cached edge<i to recognize long identifiers at finalization.
No new arena or scalar state. Preserve all existing token boundaries,
invalid-byte prefix, packed word truncation and padding behavior.
Inherited 11169 cases plus lexical-state byte matrix and explicit
punctuation/whitespace oracle. Same-run parent and candidate against
all five native rivals. No default/frozen promotion.

Seventy-third slice correctness accepted: 7fd4eff09cfb140c3772fe3dcf7234004673b77a, run 48567299907,
GCC/Clang normal and ASan/UBSan SUCCESS; 13063 cases each, rebuilt
lexer 5432 B SHA256
b04836418359167881555e4ee91e18d693a04f82b49a1bbb899336e09a7da37f.
Paired minimum-rival ratios parent -> candidate:
AMD EPYC 7763 Clang / Intel Xeon 6975P-C GCC:
128 1.77705->1.78223 / 1.92777->1.90055;
512 1.57521->1.60681 / 1.59724->1.62665;
1024 1.37495->1.43865 / 1.38318->1.41596;
2048 1.15655->1.21967 / 1.17144->1.22783;
repeat 1.17232->1.21942 / 1.23062->1.22846;
mixed 1.17600->1.22192 / 1.23058->1.26755.
24/24 ->24/24 median leads excluding empty, zero fivefold. No new
lead; tail regressions include Intel 2048 P99 526549->1686431 ns.
Both vendors measured. No promotion or frozen credit.

## Seventy-fourth candidate: zero-invalid class and block initialization

Retain exact S70 emitter and S73 private stream, framing, interning.
Internal classes invalid=0, blank/EOF=1, punctuation=2, identifier=4,
digit=5; active state k=4/5, emit k-3 so public token kinds unchanged.
Continuation accepts class>3 with one comparison. Anonymous arena is
zero-initialized by existing native allocation; no stores to high
byte class entries 128..255. Explicit ASCII table expansion: select
packed word once per 16 entries, then run bounded nibble expansion.
Avoid modulo and selection branch on every initializer iteration.
Same 257-entry arena and scalar count, preserve source capacity,
error prefix and sentinel. Inherited 13063 cases plus legal starts,
transition and fresh zero-state invalid-byte coverage. Exact native
rebuild and same-run five independent rivals, no default promotion
or frozen credit before verified evidence.

Seventy-fourth slice correctness accepted: 6df9a4726f8571946580197719d92a3b7abaf07f, run 48568110216,
GCC/Clang normal and ASan/UBSan SUCCESS; 13953 cases each; rebuilt
lexer 5360 B SHA256
c272278c5c1a954b85a7ea4661b1af5fd23d4d99c65738c8e5476acf8b759377.
Paired minimum-rival ratios parent -> candidate:
Intel Xeon 6975P-C GCC / Intel Xeon 6975P-C Clang:
1 2.12805->2.21169 / 2.09172->2.13540;
128 1.90683->1.88822 / 1.94120->1.86683;
512 1.60717->1.63001 / 1.60060->1.66887;
1024 1.44542->1.42910 / 1.50562->1.45903;
2048 1.24638->1.25715 / 1.23334->1.23569;
repeat 1.24079->1.23594 / 1.26393->1.26667;
mixed 1.25046->1.24869 / 1.28886->1.26010.
24/24 ->24/24 median leads excluding empty, zero fivefold. No new
lead; mixed regressions; no AMD evidence. No promotion/frozen credit.

## Seventy-fifth candidate: direct intern ID indexing

Retain exact S70 emitter and S74 private stream/grammar/packed lexer.
Store intern head/tail at one-based indices matching existing hash
slot values, reserve zero sentinel and extend each array by one u64.
Migration scans 1..nn, linear lookup scans 1..nn, insert increments
nn before writing, cap remains 2048. Hash/probe formula unchanged,
public first-seen token remains 2^63+idx-1 (computed as 2^63-1+idx).
Eliminate two index subtractions per successful hash probe and one
token arithmetic operation; no altered source/grammar/capacity.
Inherited 13953 cases plus migration thresholds, repeated hits,
collision/wraparound and full capacity prefix oracle. Same-run
candidate and parent against all five rivals. No frozen credit or
default promotion without exact evidence.

Seventy-fifth slice correctness accepted: f5f6c49765c1ecbc68a6ae6f2b94ae0f9bef911b, run 48568717816,
GCC/Clang normal and ASan/UBSan SUCCESS; 14117 cases each, rebuilt
lexer 5336 B SHA256
6ce35f21da4fdae77ef197b870cd04798b6fddbf5c43cefbcf2ebc07f0991e21.
Paired minimum-rival ratios parent -> candidate:
AMD EPYC 9V74 GCC / Intel Xeon 6975P-C Clang:
128 1.90840->1.87716 / 1.91721->1.88458;
512 1.73500->1.67365 / 1.55869->1.59314;
1024 1.58854->1.52064 / 1.43911->1.41808;
2048 1.41170->1.37507 / 1.21962->1.20396;
repeat 1.41254->1.38204 / 1.24226->1.21593;
collision 1.90642->1.92680 / 1.87052->1.95368;
mixed 1.39784->1.40524 / 1.24765->1.25633.
24/24 ->24/24 median leads, zero fivefold, no new lead. Larger
workload median regressions and some tail regressions. Retain S75
as correctness-verified experiment, not performance baseline.

## Seventy-sixth candidate: collision-adaptive odd-stride double hashing

Fork S74 lexer source (not S75, because of larger-workload regressions),
same exact S70 emitter. Retain hash mix and high 12-bit primary bucket.
On collision derive odd step = 2*(hash mod 2048)+1, and probe modulo
4096. Coprimality ensures all buckets are reachable. Migration and
lookup must use identical step; no extra step computation on initial
empty bucket or first-probe exact hit. Full head/tail comparisons,
first-seen IDs, cap 2048, grammar, framing and error prefix preserved.
One extra scalar, no extra arrays. Inherit all S75 tests plus actual
same-primary/same-stride pairs, odd-step period proof and head/tail
variation. Paired S74 vs S76 and five independent rivals; no changed
benchmark fixture, no default promotion or frozen acceptance.

Seventy-sixth slice correctness accepted: 8eb85cd750243fcdf98548439fb8fffb10df7060, run 48569386153,
GCC/Clang normal and ASan/UBSan SUCCESS; 14165 cases each, rebuilt
lexer 5624 B SHA256
84bca3941b50eba6f793b0344db0832f2468a76b9992d97f902c3a099acebac1.
Paired S74 -> S76 minimum-rival ratios:
AMD EPYC 9V74 GCC / Intel Xeon 6975P-C Clang:
128 1.89392->1.86540 / 1.87845->1.91978;
512 1.76413->1.73325 / 1.59300->1.61521;
1024 1.56925->1.54962 / 1.44300->1.45868;
2048 1.36864->1.35476 / 1.23882->1.22081;
repeat 1.39820->1.37722 / 1.24144->1.19107;
collision 1.90632->1.85679 / 1.89569->1.92136;
mixed 1.40229->1.41373 / 1.28355->1.26403.
24/24 ->24/24 median leads; zero fivefold, no new lead,
mixed regressions and some tail regressions. No default/frozen credit.

## Seventy-seventh candidate: eager linear-probe intern table

Fork S74, not regressing S75/S76, same exact S70 emitter.
Initialize hash table through existing zero-filled arena. Use
the established hash formula and linear probing from the first
long identifier; remove ready state, small linear search and
32-entry migration. Preserve exact head/tail comparison, first-seen
numbering, cap 2048, 4096 buckets and zero sentinel. Short identifiers
do not enter table. No extra memory; one fewer scalar. Small-stream
hash overhead is an explicit tradeoff, not presumed improvement.
Inherit S76 correctness cases, add early collision and mixed short/long
oracle. Paired S74 versus S77 on same runner and five independent
rivals, no change to fixed acceptance ledger or default.

Seventy-seventh slice correctness accepted: 8a3d31042aa8b78c8bdc823278b83aa61878258a, run 48570221225,
GCC/Clang normal and ASan/UBSan SUCCESS; 14217 cases each, rebuilt
lexer 4608 B SHA256
e406c0338da69be46712acf294308c0c6b6dde49d775b8038e98dcc9fcc65b87.
Paired S74 -> S77 minimum-rival ratios, Intel Xeon 6975P-C GCC / Clang:
32 2.18296->2.00872 / 2.13482->1.96565;
512 1.62075->1.64366 / 1.64871->1.65950;
1024 1.43848->1.41665 / 1.45771->1.45435;
2048 1.21806->1.20914 / 1.20523->1.20468;
repeat 1.22565->1.20509 / 1.22516->1.21009;
collision 1.94375->1.84092 / 1.90070->1.92808;
mixed 1.26141->1.23225 / 1.26921->1.26675.
24/24 ->24/24 median leads excluding empty, zero fivefold.
752 B smaller, but median and tail regressions; no AMD result.
S77 not promoted; frozen ledger unchanged.

## Seventy-eighth candidate: shared identifier accumulator

Fork S74, preserve exact S70 emitter, adaptive intern table and
classification. Use v as a common active accumulator in both
identifier halves; on the first admitted ninth byte only, save
the completed head in low and reset v, then append to v. The shared
bounded continuation loop replaces the duplicate head/tail loops.
At long-token finalization use (low,v) in the existing hash,
full comparisons and stored (head,tail); at <=8 bytes v remains
the original inline token, numeric behavior unchanged. No additional
locals, arrays or reads. Preserve error prefixes, 16-byte identifier
limit, framing, and exact first-seen IDs. Inherit S77 correctness
suite plus 577 transition/mixed/state cases. Same-run S74/S78 vs
all five rivals. No default or frozen credit before evidence.

Seventy-eighth slice correctness accepted: 1c699e671b53a77adc1eeba777bc60e0f382ac20, run 48571255144,
GCC/Clang normal and ASan/UBSan SUCCESS; 14794 four-engine cases
each; lexer 5120 B SHA256
b15dea254402920bf47b449a01ac21b3a1e420d8b31ba64c1d7a79a13c628efa.
AMD EPYC 7763 and Intel Xeon Platinum 8573C, 24/24 median leads,
0/24 fivefold; larger mixed regressions and tails. Keep S74 baseline.

## Seventy-ninth candidate: native home compare and STC-only ledger

Retain S70 emitter features. Main-only validated compare/branch fusion
can omit the first RAX load if LHS has register home and RHS is another
home or sign-extended 32-bit immediate. Emit CMP r64,r64 or CMP r64,imm32
directly, with existing unsigned condition and branch relocation.
Existing marker 17 removes the load slot; marker 23 emits comparison.
All other forms retain prior routes. Source limit 16384 enforced.
Inherited native tests plus 1050 exact new cases with homes/spills.
Paired S74 lexer under S70/S79; new independent STC arithmetic process
suite, branch/chain/dual, six iteration counts, exact output oracle,
31 randomized samples per engine, raw ns, P95/P99 and ELF/source hashes.
Native STC-generated binaries, not C Stage0 measurements. Stage0 only
builds bootstrap seed and independent oracle; Python only test harness.
V117 historical C compiler ledger remains separately frozen 292/2700,
not STC acceptance. New STC process scores cannot be substituted for
body-only or cold compile metrics. No default promotion or frozen credit.

Seventy-ninth slice correctness accepted: 44ad44290cabe57879c64a681ab8fae5af20d25a, run 48573621755,
GCC/Clang normal and ASan/UBSan SUCCESS. 1050 new home comparisons
per config, all inherited tests. Emitter 34032 B SHA256
85bfdf23a997e05a956f044b8501c23b0f2f6bc30a40b09f45feddf1e13277de.
Native STC arithmetic process: 72 independent input cases per normal
job, 15/18 median leads per Intel host, 0/36 fivefold (0-iteration
calibrations included); both hosts Intel, no AMD evidence.
100000 iteration branch: 724986/433035 ns (0.59730) on Xeon 6975P-C,
947429/538018 ns (0.56787) on Xeon 8573C (FIRIN/fastest rival).
Chain: 483224/461454 (0.95495), 620603/574232 (0.92528).
Dual: 530782/493567 (0.92989), 679493/607610 (0.89421).
All 24 nonempty lexer cases lead, zero fivefold. No new frozen
credit, separate STC process-only scope, no default promotion.

## Eightieth candidate: direct register-memory comparisons

Extend S79 marker 23 to mixed main local operands, one home and
one spill. Emit CMP r64,[rbp+disp32] or CMP [rbp+disp32],r64
with explicit REX.R and original operand ordering. Remove one
eight-byte load slot, keep exact unsigned condition and near
branch relocation. Memory operands are validated allocated scalar
locals; no array, call, or new side effect. Spill/spill, immediate
left and wide constant fallbacks unchanged. Retain all prior
tests and add 525 cases with forced register-home selection and
exact encoding checks for both operand orders, three homes, two
spills, unsigned boundary values. Paired S79 vs S80 STC emitter
and five independent native rivals for same lexer and arithmetic
fixtures. C Stage0 remains seed/oracle only, not timed compiler.
No V117 or default acceptance.

Slice 80 initial run 48574308361 failed both jobs at exact encoding
fixture b/d: the test assumed home order a,b,c while equal write
counts plus comparison access change score ordering. Both native
self-rebuilds 34440 B and preceding 1050 cases passed. Fix fixture
using 10/7/4 writes for a/b/c, 1 for d/e; gaps exceed the maximum
two comparison accesses. Preserve exact instruction assertion,
native output oracle and emitter source unchanged. Rerun exact SHA.

User requirement: compiler implementation must migrate fully to STC,
not leave the production compiler in C. The C17 historical compiler
is Stage0/reference only. Add current optimized integrated rebuild:
S74 packed lexer, STC parser, S80 native emitter, three consecutive
complete native generations, byte equality of all components, delete
private previous generations, independently verify 70 programs and
five rejects. No Stage0 calls in rebuild path. Python only orchestration
and oracle; standalone STC driver and full-language parity remain
unmet. Keep pinned historical bootstrap and C recovery source until
full parity is proven; no default promotion. No frozen C benchmark
credit toward STC performance.

Eightieth slice corrected exact b62e1555f31a12a42ac50d7c94681a02d390f322, run 48575123533:
GCC/Clang normal and ASan/UBSan SUCCESS. 525 mixed register-memory
cases per config; emitter 34440 B SHA256
747cde12b2f58170d4bee806ce25bb960910b07bf526afabcc4d81c047e2e029.
Integrated native STC components:
lexer 5208 B SHA256 9b2e79b4a11e98b7f395a3ec916131e30f985e9786c552489d2e15c9d9d0e30e;
parser 22936 B SHA256 a02bcf5cfaaf50b65c768f5eacba12f2fc7272dda45c4fb322ccad58035b9767.
Three complete succeeding generations each config, 36/36 exact
rebuilds total; 280 program cases and 20 rejects, zero Stage0
invocations after seed. 24/24 nonempty lexer leads, STC arithmetic
32/36 process leads including zero-iteration calibration, no fivefold.
100000 iterations AMD EPYC 7763 GCC / Intel Xeon 6975P-C Clang:
branch 836280/697011 ns (0.833466) / 737910/433177 (0.587032);
chain 630737/730733 (1.158538) / 484446/472816 (0.975993);
dual 695588/703453 (1.011307) / 537527/500385 (0.930902).
No default promotion; no historical C acceptance credit.

## Eighty-first candidate: wide integrated STC compiler

Integrate existing STC wide parser (only two source-coordinate
limit constants differ) with exact S74 packed lexer and S80 emitter.
Build seed from pinned STC components, then native generations 2/3/4
with prior private generation removed. All three component binaries
must be byte-identical across generations. Verify actual emitter
source padded to 16383/16384/16385/32768/65535/65536 bytes, both ends,
without changing generated emitter bytes. Nonpadding programs with
600/700/900 assignments, exact independent wrap oracle, old/new
source boundaries, forged positions, record-budget exhaustion and
truncated/oversized input. No token/IR/local cap expansion; source
cap alone increases 16 KiB to 64 KiB in integrated path.
Original pinned CLI unchanged; new standalone STC driver requires
file/process intrinsics not yet admitted. No new performance
measurement or frozen credit in this capability-only gate.

S81 initial harness correction: invoke the wide test with the bundle
argument only, and explicitly rebuild the initial STC-emitted S80
binary to the previously verified fixed point before seeding the
integrated generations. No change to compiler source. Original run
48579261290 retained as separate evidence; corrected SHA gets only its
own push-triggered run, never a duplicate run of the original SHA.

S81 corrected run 48579385804 both jobs reached exact wide parser
22936 B SHA256 4a8fcc56045d441e01d3900f194d0630a19228265f30bfbea860206c46591907
and all three integrated generations, 12 padded emitter rebuilds,
24 large-program oracle runs and 7 parser rejects before a final
framing assertion failed. The fixture pack(65536,32) is not a
whitespace-only word: it contains seven NUL bytes and should fail
lexically with 65 before EOF. Keep exact 74 for an all-space first
word followed by EOF, missing word and short word, add explicit
expected output and diagnostic tuple. No compiler source changes.
Add separate hash-pinned 64 KiB transitional host launcher, based
on the existing packed CLI, using exact integrated generation
hashes. Test 14 file/limit/reject/exclusive/hash/self-compile cases.
No C or Python during launcher invocation; Bash/coreutils remain
host dependencies. Standalone STC CLI and full-language parity are
still unimplemented, so no full self-host or default promotion.

Eighty-first slice exact f25f135ae756ade1b91e682f8735972752ac573b, run 48580169773:
GCC/Clang normal and ASan/UBSan SUCCESS. 36 generation rebuilds
plus 48 padded emitter rebuilds, 376 program oracle runs, 76
explicit rejects, 56 launcher cases. Integrated parser 22936 B
SHA256 4a8fcc56045d441e01d3900f194d0630a19228265f30bfbea860206c46591907.
Lexer 5208 B, emitter 34440 B unchanged. Source cap 65536;
no Stage0 after seed; pinned Bash host launcher validated.
No standalone STC driver, full-language parity, performance
acceptance or frozen credit.

## Eighty-second candidate: separate parser token budget

New STC parser derived from accepted wide parser. Increase scalar
token-record counter limit (including EOF) from 8192 to 32768.
Source remains 65536, IR remains at most 8191, operator arrays
remain 8192. Explicit pre-write guards at every operator-stack
push and every IR code append, rejecting with 65 before exceeding
physical arrays or admitted IR count; no changed opcode/IR format.
Test exact token counts using newline records, deeply nested
parentheses up to physical stack bound, independent write/IR limit
programs and existing wide integrated fixed-point rebuilds.
Seed remains bounded old STC compiler; no C invoked after seed.
No launcher promotion until new binary pin is validated; S81
launcher preserved. Capability gate, no independent speed claim.

Eighty-second slice exact 63942b323cc9305ee56d3e50fcd711acb09ae571, run 48642526170:
GCC/Clang normal and ASan/UBSan SUCCESS. 84 exact rebuilds,
76 token/stack/IR boundary cases, 376 program cases and 76 explicit
rejects; token cap 32768, stack 8192, IR 8191. Parser 23896 B SHA256
d0033545b6c6340328907f4c9453d6e8557f9cc898b011196ba8b6e00fae6639.
No new rival performance acceptance, no standalone driver, no
historical C credit. Main and old pinned launcher unchanged.

## Eighty-third candidate: direct STC operator tables

Remove precedence and instruction helper functions from S82 parser.
Two zero-initialized 256-element arrays, five exact entries each,
preserve all mappings and the zero default. Explicitly reject
out-of-range punctuation in operator position; stop precedence
pop at non-operator markers before indexing. All other opmap
accesses follow existing pop bounds. Keep checked stack/IR capacity,
token/source caps, function markers, reserved lookup and emitted IR.
Integrated native rebuild and inherited capacity suite; exact paired
IR/error comparisons, independent arithmetic oracle, forged values
and same-run raw ns/P95/P99 parser timing. Internal diagnostic only,
no independent five-rival claim or frozen ledger credit.

Eighty-third slice exact f4cbfb727458d3df24fd30177a38d3e9cb1e766c, run 48644539415:
GCC/Clang normal and sanitized Stage0/oracle SUCCESS; 2476 exact
differential cases (619 each), 84 exact rebuilds, 76 capacity
cases. Parser 24008 B SHA256
30d4c9d1b9f9aedb3112771950910318f6a8c3f3a6ec4c73efd4896a4fb8c724.
Internal paired S82/S83 process median ns GCC / Clang:
small 153706->155719 / 241183->235895;
compiler 487864->489982 / 557609->557699;
arithmetic 504545->499191 / 580604->567785;
parentheses 640923->670212 / 741626->750640.
Mixed results and 112 B growth; retain S82 as conservative base,
S83 as verified experiment. No independent rival or frozen credit.

## Eighty-fourth candidate: balanced reserved-symbol decision tree

Fork accepted S82. Replace the 23 unconditional equality checks in
reserved(v) with an unsigned balanced binary partition tree. Each
path reaches one equality leaf after at most five less-than tests;
at most six comparisons. No extra arrays, local variables or new
opcode; single final return preserves the restricted function grammar.
Keep exact original set, token and IR bounds, source grammar and
error semantics. Inherited S83 differential suite plus explicit
reserved set, neighbors, high u64 values and four declaration states;
independent oracle rejects all reserved keys. Same-run internal parser
timing including 64 declarations, raw samples and tail latency.
Separately bind the S82 transitional host launcher to its verified
parser SHA, preserve S81 launcher, test exclusive output, tamper,
self-compile and new token-cap boundaries. Bash/coreutils remain
temporary host dependencies; no standalone STC CLI claim.
No promotion, frozen credit or C compiler source changes.

Eighty-fourth slice exact 15c23e8ad7ba876f130667f5b6cf9c261879f09f, run 48648287470:
GCC/Clang normal and sanitized Stage0/oracle SUCCESS. Four
configurations each 3009 exact IR/error cases including 2390 reserved
key cases; total 12036, reserved subset 9560. 84 exact rebuilds,
76 capacity cases, 376 program oracle cases, 72 S82 launcher cases.
Source-level independent interval-partition proof covers all u64
values: 23 disjoint leaves, exact 23 accepted keys, max six comparisons,
all unrelated parser source byte-identical. Parser 24936 B SHA256
9147a5bfec09ae1dca95ee3818f2b2d70731f84efa257612a194d79c13fc9cc3.
Paired S82/S84 process median ns GCC / Clang:
small 307044->307666 / 175399->176257;
compiler 757326->755502 / 621624->624376;
arithmetic 772073->748168 / 622280->627758;
parentheses 930018->966337 / 854968->866116;
declarations 342280->329206 / 185905->186530.
Mixed median/tail regressions, 1040 B growth. No speed promotion.
S82 pinned transitional launcher now independently verified with
32768-token capacity and exact component hashes; no C or Python
at launcher invocation, Bash/coreutils remain. Standalone STC CLI,
full-language parity and independent 5x STC acceptance still open.
No historical C ledger credit. Main unchanged.

## Eighty-fifth and eighty-sixth candidates: bounded wide arena and IR

S85 forks conservative S82 and S80: allow 16384 elements per array, retain
131072 aggregate elements (previous 16 x 8192 worst case). Parser checks
aggregate before committing each declaration; emitter independently checks
remaining budget before accumulating. Existing mmap size and imm32 array
addressing limits remain unchanged. S86 is built using S85, expanding only
IR arrays to 16384, admitted count to 16383, break sentinel to 16384,
and branch target ceiling to 16382. Operator stack remains 8192. No
change to IR wire format, pinned S82 launcher, old source, or C recovery.
Gate checks native fixed points, old exact parity, arena limits, IR limits,
forward/backward branches, break fixups and independent output. Status:
PREPARED; no acceptance or performance claim until exact CI evidence.

S85/S86 exact source a251a2e32d6562d4ce83ab41ca4651207c38c5f6,
tree b68410ba2bb567f19d94f7a0a8159ca9a514e13a, run 48763634390:
GCC and Clang normal and sanitized Stage0/oracle SUCCESS.
Four configurations, each 57 capacity/native/error checks, 10 old
exact IR/ELF parity cases, and 9 byte-identical component rebuilds.
Totals 228 checks, 40 exact parity, 36 rebuilds. All four configurations
agree on hashes. S85 parser 24136 B f7b092092307abba91259b88baec360c60c11750d616a44b18ead85d436abaa5;
S85 emitter 34504 B d56a1238db5898ca7f2e0405210268d211a4cc0ecb0ce58a357e0606b4ea9438.
S86 parser 24136 B 70dc5e6e74a9dc36446c0278cf508db8543e2a541bf67f37218dc838a9f70248;
S86 emitter 34504 B b7153f8f1b2c048cf52e621a0a702bb942bcf3f74c00b89dc12a4b255b7a8aee.
Lexer unchanged 5208 B. S86 total 63848 B, 304 B larger than S82/S80.
Capacity gate VERIFIED, not performance promotion. Existing launcher pins
unchanged; no native CLI, independent five-rival or frozen C credit.

## Eighty-seventh candidate: native raw byte input and source framing

Fork S86. Add main-only reserved input8 expression, IR opcode 27 with
zero argument; emitter checks depth, scope and operand. Inline Linux
x86-64 read(0, stack_byte, 1): return 0..255, EOF=256, retry EINTR,
exit 74 on other errors. 64-byte exact block, no changes to existing
input64, helper offsets, arena or callee-saved register homes. Raw STC
source frame adapter buffers up to 65536 bytes and writes canonical
length + little-endian padded words only after EOF; overflow rejects
with no stdout. One syscall per byte is a bounded foundation, not a
performance claim. Exact self-rebuild, byte domain, EOF, error,
effect order, old binary parity, forged IR and framing gate PREPARED.
Dynamic EINTR injection, argv, pathname, file opening, process/pipe,
publication, hashing and full native CLI remain open.

S87 exact source 89a82766c39141f2eb63c1d91b3af9c5aa8df723,
tree 3ca18d1e1c8f12c254f6b100ae40002b5fd3cceb, run 48764069757:
GCC/Clang normal and sanitized Stage0/oracle SUCCESS. Four configs
each 295 native/negative/framing checks and six exact rebuilds:
1180/1180 checks, 24/24 S87 exact rebuilds. Parser 24464 B SHA256
20fdfc0e9b9ad4505ce505d3dda3b5028255c9e3286623fad6335c6385f61daa;
emitter 34936 B SHA256
32484c9e83ea43c074f4d47218456559bb95262c1c4f3fd2c9818c6b4dd66108.
Native raw framer 1248 B SHA256
4fdd480ea290ee2e7f3f380aa2b13abd308fc360770345409beb44ec3fbf65c5.
All four configurations agree. EOF, byte domain, EBADF/EAGAIN, mixed
input64 and exact framing through native lexer/parser/emitter passed.
EINTR retry verified statically only; dynamic signal injection not run.
No standalone driver or performance claim.

## Eighty-eighth candidate: direct two-home arithmetic update

Fork verified S87 emitter. Existing three register homes only; no general
allocator claim. When the exact self-update pattern loads two assigned
homes and applies ADD/SUB/IMUL/XOR, reuse the single-word in-place
fusion route with register operands instead of moving through RAX.
Require destination equal first operand; preserve immediate route and
all cold/spilled cases. Existing verified boundary, side-effect order
and size-delta rules apply. 36 opcode/pair cases including self-alias,
wrapping oracle, spill fallback, exact old binary parity and two native
fixed-point generations. Separate 101-sample paired process benchmark
against S87 and GCC/Clang/G++/Clang++/rustc, zero-iteration calibration
separate, raw ns and ELF hashes. PREPARED, no speed promotion.

S88 exact source 4b256e8a3949f08ff679e1ed0e1f2166e9f92b30,
workflow corrected at bebdbbb646dee44eddda8c8bf57782b560f781cd,
run 48764588355: GCC/Clang normal and sanitized SUCCESS.
Each of four configurations: 36 opcode cases, 244 oracle checks,
5 old exact parity, 6 native rebuilds. Totals 144/976/20/24.
Emitter 35736 B SHA256
08400cfe01240f9f92be97825b8bd71e1a4d018c4beab15d8ef66217393c297c.
Independent 101-sample median process scores (FIRIN/best rival ns):
EPYC 9V45 at 100000: branch 565724/483672, chain 378886/531993,
dual 385328/518227; EPYC 7763: branch 752851/718568,
chain 577746/739157, dual 637016/713208.
28/30 nonzero rival wins, 0/30 fivefold. Zero calibration 6/6 wins,
0/6 fivefold. Both runners AMD; no Intel or kernel-only claim.
Mixed small regressions; retain S88 as verified performance experiment,
fork S87 for native CLI development. First workflow run 48764541568
failed due to misplaced timing argument; no acceptance from it.

## Eighty-ninth candidate: native process argv access

Fork S87 conservative CLI baseline. Main-only reserved argcount and
argbyte[packed_index] expressions, opcodes 28/29. Linux initial stack
access via main RBP (argc at +8, argv pointers at +16). Index high 48
bits, byte offset low 16 bits; check index before pointer read and
stop at first NUL, return 256 at missing argument or string end.
No pointer exposure, no environment access, no arbitrary write.
48-byte scan block, 8-byte argc block. Existing prologue unchanged;
only RAX/RCX/RDX scratch, evaluation depth conserved for argbyte.
Offset lookup is linear; not a bulk copy or speed claim. Independent
native argument oracle, exact opcodes, forged IR, reserved names,
non-UTF8 bytes, empty args, boundary offsets, scratch/stack checks,
old IR/ELF parity and two exact native rebuilds. PREPARED.
Native CLI still needs file/process/publish operations.

S89 initial exact 7a784ca1cfd6c4b084a9c1f0591f442302194231,
run 48765188456: both normal jobs failed at mixed input64/input8
oracle after argv tests. Native components rebuilt byte-identically,
but no S89 acceptance. Existing S87 input64 helper prefetches up to
4096 bytes into R13/R14/R15; S87 input8 bypasses that buffer, losing
already-prefetched bytes. Retain original candidate and failure.

## Ninetieth candidate: shared buffered native byte/word input

Keep S89 parser and argv opcodes. Replace only input8 block in a new
emitter. Consume the existing input64 unread buffer first; on empty
refill up to 4096 bytes, reset position, retry EINTR, EOF=256,
other errors exit 74. No new mmap or buffer allocation. Existing
input64 helper compacts remaining bytes, so arbitrary byte/word
interleaving preserves stream order. input8 error retains the previous
direct exit contract; input64 truncation retains its flush contract.
80-byte inline block; existing helpers and arena unchanged.
Gate retains failed argv oracle unchanged, independently checks all
bytes, mixed order, 4KiB boundaries, truncated words, fragmented pipe,
invalid descriptors, raw frame parity and exact STC rebuilds.
Paired S87/S90 framing diagnostics use 101 samples + 5 warmups;
not independent rivals. PREPARED; dynamic EINTR injection open.

S89/S90 integrated exact source 609efdce96c3371e107fb6e32db8333734d9baf7,
tree c5d9b7d50c8290258c1d77fb7d10819a12cb8330, run 48765526142:
GCC and Clang normal and sanitized Stage0/oracle SUCCESS.
Four configurations each: 584 argv checks, 304 buffered input checks,
5 unchanged old exact IR/ELF parity, 6 exact native rebuilds.
Totals 2336 argv checks, 1216 buffered input checks, 20 old parity,
24 rebuilds. Previously failed mixed read oracle passes unchanged.
Lexer 5208 B unchanged. S89 parser 25120 B SHA256
fbb9f08e4dc5f404953e2a62fa1ec2764053e253c9817789628ea4a607f08563.
S90 emitter 35592 B SHA256
5d7fb390411faf0f53dadadab570bbeb9564208a638e9617aa7205e03065b8c3.
Native raw framer 1280 B SHA256
e132d7e2f1305ad8e91f3f7bb1b8db4af2f137cb77ff3630b8216e0f7415f9ae.
All four configurations identical; compiler components total 65920 B.
Seed after initial chain uses no C. Both timed jobs Intel Xeon 6975P-C,
101 samples + 5 warmups, S87/S90 paired process median ns:
GCC seed: 0 B 157671/158720; 1 B 163558/164840;
4096 B 856357/185235 (4.623x); 65536 B 11240581/521491 (21.555x).
Clang seed: 0 B 147269/147947; 1 B 155025/154733;
4096 B 841217/171718 (4.899x); 65536 B 11131376/490561 (22.691x).
Large input internal gain, negligible tiny-input regressions, no
independent-rival or frozen 5x credit. S90 is the verified CLI
development baseline (S89 initial failing emitter remains archival).
No AMD framing score, no dynamic EINTR, no standalone driver.
Existing S82 launcher pins unchanged. Main unchanged.

## Ninety-first candidate: bounded native file input

Fork verified S90. Main-only reserved filein[argv_index] opcode 30,
zero operand, one stack input replaced with status. Linux x86-64
264-byte native block: openat(AT_FDCWD, argv[index], O_RDONLY |
O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC), fstat the same fd, require regular
file, dup2 to stdin and close temporary descriptor. Handle fd=0 without
closing it; clear CLOEXEC on fd=0. Reset shared R14/R15 input state only
on success. Return 0, 65 invalid argv index, 66 missing/nonregular/open
failure, 74 fstat/dup/flag failure. Retry EINTR on open/stat/dup/fcntl;
do not retry Linux close. Preserve register homes and output buffer.
Final path component symlink rejected; parent symlinks are not prohibited,
and special files can be opened before fstat (nonblocking is not a
universal device safety guarantee). This is not a filesystem sandbox.
New STC file framer accepts exactly one pathname and retains 64KiB
bounded framing semantics. Independent tests include failed-switch
buffer preservation, fd zero, low RLIMIT_NOFILE, FIFO and symlink,
forged IR, old binary parity, raw file oracle and fixed points.
PREPARED. No write/create, general fd API or standalone driver claim.

S91 exact 14b19d7ac2009e9bb7642d6fbe83a50a58fdddd0,
tree 40cc8cc490d0efacd997ffe094eefd787a656201, run 48766331722:
GCC/Clang normal and sanitized Stage0/oracle SUCCESS. Four configs
each 50 checks, 8 old IR/ELF parity, 6 native fixed-point rebuilds:
200/32/24 PASS. All four hashes identical. Parser 25448 B SHA256
c0664a9f9dc6852cb8a33b190e0da0faf2db16741a1799991af405764fc3d0ce;
emitter 36840 B SHA256
334c3f50b09f41693ba8b28a8ca55e701c4c36a03edc86150dc4886bfa44bba8.
Native file framer 1672 B SHA256
ddc37fda80228a515ca6ed9825d739074c3061c7367780cc95a6216b24647efc.
Seed after initial chain uses no C. No standalone CLI, no speed claim.
S91 is the verified native file-input baseline.

## Ninety-second candidate: native write8 byte output

Fork S91. Main-only write8 expression statement, opcode 31,
zero operand, exactly one stack value, prefix ends. Reject value >255
with exit 65 through existing flushing exit helper. Append one byte to
the existing output buffer and immediately call its checked flush
helper. Preserve old word-only binary and existing helper offsets.
40-byte inline block, two rel32 targets checked independently.
Immediate byte flush deliberately avoids mixed byte/word alignment
or capacity corruption in the old word helper; this is not the final
high-throughput output design. Existing flush handles partial writes,
EINTR and I/O error 74. Raw file copy example implemented in STC.
Gate all 256 bytes, invalid u64, mixed word/byte boundaries, register
homes, closed stdout, /dev/full, malformed IR, exact old parity,
native file copy and two fixed points. PREPARED. No throughput claim,
exclusive file output, process handling or standalone CLI yet.

S92 exact source 7770bed3ce7c9c7864accf7e7197a111c65f137a,
tree 10ad623625adc33628b8753aaf0b0a61c5a8b432,
CI 48766698202 GCC/Clang normal and sanitized Stage0/oracle SUCCESS.
Four configurations each 302 checks, 9 old exact parity and 6
native rebuilds. Combined 1208 checks, 36 parity, 24 native rebuilds.
Lexer 5208 B SHA256 9b2e79b4a11e98b7f395a3ec916131e30f985e9786c552489d2e15c9d9d0e30e.
Parser 25616 B SHA256 c964062909a62932496fcb2b0a4f2d595a43d6825b18a3fa4f1adb77d245c3e4.
Emitter 37496 B SHA256 2c4c154983285c8af934dff4c5f62c93928f0ee960f9ea578233b7d0f2c031be.
Native byte copy 1112 B SHA256
683ffda3369463a2c00cfce419ada9a57202daafb12e7bf585acb366d9badcde.
All four configs identical. Raw copy verified, but S92 per-byte flush
is a performance gap; S92 accepted as correct, not as fastest.

## S93 candidate: shared 4KiB buffered byte+word output

Fork S92 parser and language semantics unchanged. Main write8 opcode31
uses 48 byte native block: range check 0..255, write one byte,
increment RBX, call existing checked flush helper only at 4096.
Main write64 opcode9 emits 24 byte block: pop u64, preflush if RBX>4088
(protect against crossed buffer end), call existing word store helper
which flushes at exact fill. Both retain 4096-byte shared output ring,
contiguous raw bytes, old flush's partial-write and EINTR behavior,
error 74, invalid byte 65 and output on exit. Two rel32 calls to
fixed legacy native output helpers. Verified with local independent
assembly of both literal instruction skeletons.
Earlier write64 ELF representation deliberately changes; require
functional output equality rather than dishonest whole-binary equality.
S93 bootstrap first generation may differ; two subsequent independent
native generations must be byte-identical.
CI gate: 4096 exact positions with a crossing u64, all 256 bytes,
invalid u64, mixed word byte and long register-home loops, I/O failures,
native file copy, 101 paired process samples versus S92.
This is internal STC output performance, not independent 5x rival.
PREPARED; production and standalone CLI remain gated.

S93 initial source 5c266f63e9976bbce4de24071245e5fb60c9b5cf,
CI 48767899677: GCC/Clang both failed at first-native emitter
ELF file-size exact check, no S93 acceptance. Root cause located
in inherited two-pass width normalization: opcode 9 declares
48 bytes then subtracts a fixed 40 bytes after fusion to emit
the original 8-byte word store. S93 changed final emitted width
to 24 but incorrectly declared 24, leaving negative 16-byte
effective offset. Correct declaration is 64 (=24+40).
Fix isolated to opcode9 declared width, with existing 40-byte
compaction and all S92 compatibility retained. New exact SHA required.

S93 final source c8779a17dc40862e9951fc7ef65649f2e670edc1,
tree 054e411a0d395fb6bf1f0bd184f2f4494e35afbb,
workflow run 48768752799 GCC/Clang normal and sanitized
Stage0/independent native oracle 2/2 SUCCESS.
Four configurations, each 4401 independent output/byte/word/copy
correctness checks, 4 byte-exact unchanged ELF parity checks,
6 exact self-hosting rebuilds after one explicit bootstrap transition.
Total 17604 checks, 16 old exact parity, 24 fixed-point rebuilds PASS.
GCC/Clang and sanitized/normal native component SHA256 identical:
lexer 5400 B SHA256 f778885b5a18178f66328de18d34065a482fba8d6e772fdb119c373237b8450e;
parser 25728 B SHA256 0335a70be548e963f0fcd7d34026ebcf44ba52bb01c3dda8fbd0a7723857436b;
emitter 40608 B SHA256 85687d451ab3b2fff51f5f0bd7943a581edb940cd8409da35080c1283f53be67.
Total components 71736 B. Native raw copy 1120 B SHA256
62e2c4b9843e71c0ed8bb100b0dd49e8e4a701c66af0a9cf4f83fe52a83d5bfb.
102 independent paired process launches per side including warmup?
Precisely 101 measured paired samples + 5 warmup, random interleaved
native source file copy against S92, Intel Xeon 6975P-C:
GCC: 0B 113407/113050 ns 1.00316x; 1B 116770/116790 ns
0.99983x; 4096B 1375383/154804 ns 8.88467x;
65536B 20133547/338958 ns 59.39835x.
Clang: 0B 110748/112195 ns 0.98710x;
1B 115447/113803 ns 1.01445x;
4096B 1343623/167060 ns 8.04276x;
65536B 19316423/318711 ns 60.60796x.
Internal S92/S93 speed, no independent-rival fivefold credit.
S93 corrections and negative CI evidence:
initial run 48767899677 failed ELF size;
run 48768165841 still failed due old legacy fused write64
using eight bytes while new declared 24 and bypassing preflush.
run 48768503572 isolated 80 B = five unsafe fused writes;
run 48768615855 confirmed exact generations and failed due test
program's late let declaration; run 48768752799 fixed that test
without dropping all 4096 positions. Legacy code6/write64 fusion
disabled for safety: every write64 now gets crossing guard.
No C calls after native seed; remains not standalone, no release.
No independently rerun old frozen V110/V117 5x competitor ledger.

## S94 candidate — bounded exclusive native output

Fork S93 accepted exact native compiler. Main-only reserved fileout[index]
opcode32, 232-byte Linux x86_64 block. Checks argv index and basename
byte length 1..255 with no '/' (prevents absolute and parent paths);
returns 65 for invalid index/name. Flush existing stdout buffer to
original destination BEFORE any creation. On success openat(AT_FDCWD,
basename,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600),
retry EINTR, dup2 to fd1, close temp. If open returned fd1, clear
FD_CLOEXEC with fcntl. Status 0 success, 66 preexisting/open failure,
74 post-open setup failure. Preserves R8/R9/R10 homes and shared buffer.
Exclusive means no overwriting existing regular files or symlinks;
parent pathname traversal rejected. Not a full sandbox; post-open setup
failure might leave a newly created empty file, without risky unlink.
Preflush failure must not create a target. No general fd or process API.
Separate STC-only copy_bootstrap_exclusive.stc from native filein/input8
to fileout/write8. Tests include exact 232 B machine-code oracle and
fixed rel32, two fixed-point recompilations, old ELF parity, 128-file
low-limit fd leak check, 4095-byte preflush, fd1 closed, symlink FIFO,
invalid/traversal target protection, permissions, 64KiB+ copy.
Stage0 C remains seed only. PREPARED; CI not accepted yet.

S94 final exact source 848a40b34107b0ca13edfdbdf4a3f9c99e7a3ed1,
tree c379ae2a224d035eb454d3bc9b6c45e594d4be7f,
run 48770411857 GCC/Clang normal and sanitized Stage0/native oracle
2/2 SUCCESS. Four configs each 194 newly defined native fileout checks,
6 exact old IR/ELF parity and 6 exact self-host rebuilds.
Totals 776/776 new fileout checks, 24/24 old exact parity,
24/24 native rebuilds. Additionally inherited S93 4401 checks per
config (17604 total executions, not 17604 new cases) repeated.
Exact matching four-config components: lexer 5400 bytes SHA256
f778885b5a18178f66328de18d34065a482fba8d6e772fdb119c373237b8450e;
parser 26056 bytes SHA256
c1f2b33b088dce7f6cc0a949b7756c7e1850fd5f3463f22e8d941a0b55bd1e5f;
emitter 42344 bytes SHA256
8702ab31cfd27ddd53087b027decfd6d4baabbfa4eb906850e27efbc2589947e.
Three native compiler components total 73800 bytes. STC-only
exclusive file copy 1384 bytes SHA256
f7e16b1f17bb5f9b19c86139335f30173b775434e107de5dd1945d0a872209e5.
Source after initial Stage0 seed performs zero C calls.
Exact 232-byte code + signed rel32, 0600 exclusive single basenames,
final symlink and preexisting target denial, stdout preflush before
create, fd1 edge, 128 low-RLIMIT targets, raw copy 0..65537 PASS.
Initial run 48770131083 failed exact native opcode test because
the JS source authoring path rounded 64bit decimal constants;
source repaired using exact decimal strings, never weaken machine-code
oracle. Run 48770295688 then rejected a test containing illegal STC
exit inside a while; rewritten to break and final exit while preserving
128-target coverage. Final run passed without rerunning same SHA.
Production NO-GO; not standalone shell-free native CLI; no frozen
V110/V117 competitor 5x promotion.

## S95 candidate — native shell-free single-process spawn

Fork pinned S94. Main-only reserved spawn[argv_index] opcode33,
184-byte Linux x86-64 block. Validate unsigned arg index<argc,
reject when parent has unread buffered stdin bytes (R15 != 0)
because child would otherwise skip prefetched data. Checked flush
pending parent stdout before fork, so child output is ordered.
fork syscall57, in child execve syscall59 using original
argv[index:] and exact inherited envp from initial Linux main stack.
No shell fallback or PATH search. Child execve errors exit66 via
native syscall60, not returning into compiler code. Parent wait4
syscall61 targeted to child PID, retries EINTR, returns exit code
0..255, or 128+signal for signaled exit, and 74 on fork/wait error.
Preserve R10 register home across wait4, preserve native input/output
state. This is NOT a sandbox or arbitrary-command allowlist:
caller choosing the executable is responsible for its trust. No
automatic pipelines, no concurrent child graph or standalone driver.
Native 184-byte opcode assembled locally, exact rel32 flush call and
byte oracle, replayed native self-rebuild, old IR/ELF parity, isolation
under low fds, argc/argv/env inheritance, nonexecutable/ENOEXEC
rejection, stderr/exit status, parent stream preflush, unread stdin
guard, fileout integration, 64 fork/wait cycles and rejected IR.
Only known native STC children and system true/false/env in CI.
No independent 5x performance promotion. PREPARED.

S95 exact source d78cc597611a09aef3bde048e3cd909423c29707,
tree 6152fb85114da0879072a2b6626dc500335fe137,
run 48771067079 GCC/Clang normal and sanitized Stage0/native tests
2/2 SUCCESS. Each config: 31 new spawn checks, 6 exact previous
ELF parity, 6 native self-rebuilds, 0 post-seed C calls.
Totals 124/124 new checks, 24/24 parity, 24/24 rebuilds.
Inherited S94 and S93 regression gates executed, not counted as new.
Four configs identical: lexer 5400 B SHA256
f778885b5a18178f66328de18d34065a482fba8d6e772fdb119c373237b8450e;
parser 26384 B SHA256
bd488f2a26175b255eb8189fd6f7ebf2d3dbbe4c087af331a83da3e2db307d54;
emitter 43792 B SHA256
57fb32b6c33fd3812083c30c432caf78f287b2f10aabbc9d88ed919666e07f25.
Compiler native components total 75576 B. Native opcode 184 bytes;
shell-free fork/execve/wait4 with child exit code and input/output
guards accepted. No pipes or multi-stage orchestration acceptance;
not standalone CLI. Dynamic EINTR signal injection untested;
static wait4 EINTR retry emitted. Production NO-GO, frozen
independent fivefold GCC/Clang/G++/Clang++/Rust ledger unchanged.

## S96 candidate — STC-only four-stage native driver

Fork S95 accepted native fork/execve/wait4, S94 exclusive fileout
and S93 shared buffered output. Driver STC source reads ten argv words:
[driver,framer,source,lexer,parser,emitter,framed,tokens,ir,output].
Framer STC variant accepts source at argv1 with extra argv suffix.
Native driver creates four exclusive basename files, mode 0600:
framed source, token stream, IR stream, output ELF. It redirects
stdin/stdout and spawn/waits actual native STC framer, lexer,
parser and emitter in order, with status checks guarding every stage.
Runtime has no Bash, Python, C, PATH lookup or interpreter; tests/
bootstrap still use host C seed and Python orchestration as oracle.
No kernel pipes: process stages communicate through 0600 temp files,
which are not deleted. Output file is mode 0600 and requires a
separate chmod before being executable, so standalone production CLI
is NOT claimed. Independent byte-exact ELF oracle, 64KiB source,
wrong argc, missing/malformed/oversize source, executable failures,
exclusive output collision and shell-less PATH-empty runtime.
PREPARED; exact CI required before acceptance. Fivefold independent
compiler competitor ledger remains open; no performance promotion.

S96 exact source e37645cd994a06cff81f273a46d806ada12dc0cc,
tree dc970dc6e7238d19901ac8b5834876d166cd70b6,
run 48771735632 GCC/Clang normal and sanitized Stage0/native oracle
2/2 SUCCESS. Each config 22 new native pipeline cases and 5
independent exact output ELF comparisons within those cases:
88/88 checks and 20/20 generated ELF byte-exact comparisons over
all four configs. All previous S95/S94/S93 checks also executed
as inherited regressions, not counted as new cases.
Four configs produced native driver 3320 B SHA256
95602d58cb812c240f2f6ff63dd1ee736d64e337224ebadd0127fd13569db31a;
framer 1704 B SHA256
2fcd8912ba8031c8c4a25fbdc944c4d4a0bf1fb984bef60abf90ccfffce027a4.
Native STC compiler baseline remains S95 lexer 5400 B,
parser 26384 B, emitter 43792 B (total 75576 B).
Max valid source 65536 bytes; 65537 rejected. Five exact output
ELF files verified; failures for missing/bad/oversized source,
wrong argc, missing executable, existing staged/final target stop
before later stages; existing target preserved. Four temporary
stage files mode 0600, no shell/Python/C/PATH at RUNTIME.
The CI test setup still uses initial C Stage0 and Python oracle,
not part of the native driver runtime.
Critical S96 intermediate commit ad83e51402df2401ea97385fda4e4f4f68d56a32
mistakenly used stale S94 base tree and dropped four S95 source files.
Immediately repaired with fast-forward commit
0b4ea20b8ebe480c8400498a850841c139e82e10 using exact accepted
S95 tree 83659fa75731bd2857f9fd4fbf41c6ebb838bdad and two S96
new files. Independent GitHub compare afterwards showed ONLY two S96
added files before CI additions, no S95 files changed/deleted.
No force push, no main change, no duplicate CI.
NO release: final ELF mode 0600 needs chmod to execute; no native
pipe, safe cleanup or atomic publish. No 5x independent GCC/G++/
Clang/Clang++/Rust benchmark promotion. Production NO-GO.

## S97 candidate — provenance-guarded executable output

Fork S96 accepted exact 2/2 native shell-free driver, S95 process
spawn, S94 exclusive file creation. Add main-only expression intrinsic
sealexe opcode 34, 72-byte x86_64 inline. It does NOT take a pathname.
S97 allocates 8 additional zero-initialized bytes in the existing mmap
past its two 4096-byte input/output buffers, at [r13+8192].
Successful exclusive fileout opcode32 now uses 240 bytes (previously
232) and marks byte state 1 only after successful redirection to FD1;
failed/ineligible fileout leaves provenance unchanged. The new opcode
checks state exactly 1, otherwise returns 65 with no fchmod. It uses
the existing checked output flush helper first; fchmod(1,0700) syscall
91 retries EINTR, returns 74 on other error, sets state2 after success,
returns 0. It never opens a pathname or applies chmod to arbitrary
stdout. Output after seal is not blocked by this prototype: consumer
must seal only at the end. S97 pure STC driver matches exact S96
stages and calls sealexe only after emitter exits success. A failed
emission leaves output nonexecutable mode0600. Stage temp files remain
0600 and are NOT removed. No atomic rename or output rollback.
Generated file is directly executable after native STC driver without
a Python chmod; runtime still needs component filenames and four
exclusive temp names. Test gate verifies exact machine code 240+72 B
and rel32 flush offsets, forbidden S97 usage, stdout provenance
guard, repeated seal, sequential fileout, compile/output byte-exact
oracle and direct executable ELF. This is not an immutable code
signing/trust mechanism; generated executable trust still belongs to
caller. No general filesystem sandbox, no independent fivefold
competitor acceptance, production NO-GO. PREPARED.

S97 verified exact source 163316c2dae60cf955b6fd3de0c352fd26494c5d,
tree 22f2826fb294916bfbbe7830c60b05fcbf6a0c34, workflow 48773248769
GCC/Clang normal and ASan/UBSan Stage0/native oracle 2/2 SUCCESS.
Four configs each 23 newly defined security/ELF cases,
4 old-source behavior parity comparisons, 6 exact native self-rebuilds
after one bootstrap prologue transition. 92 checks/16 behavior parity/
24 fixed-point rebuilds PASS; previous S96 native pipeline gates also
repeated but not counted as new. Exact four config SHA256:
lexer 5400 B ae56875a6123a7e06d7085498f0b9ab119cabc4a5e4c3baef556d579ac11108b;
parser 26712 B f3654f01cdcfadca4c65813d1b35ace40e50b4ac70ec5a0c3a8c5eb3dc98d4d5;
emitter 44600 B 4996772ba62a0b21a4f0a0647a1f45ce4166e1a75b8a3e6fe82e1283029483d8.
Total native compiler components 76712 B.
Native S97 fileout opcode 240 B, native sealexe opcode 72 B.
Fileout sets an 8-byte-mmap-resident provenance flag when a new
exclusive FD1 was successfully created. Sealexe accepts only flag1,
flushes outstanding stdout, invokes fchmod(fd1,0700), then marks flag2
or returns 65/74. Four independently compiled native STC output
binaries execute directly, without test-side chmod. Temporary stages
remain 0600. First CI 48772959968 failed expected cross-generation
hash equality because mmap allocation changed; deliberate bootstrap
generation added. Second test failure was incorrect variable-form
IR reference, corrected to canonical write64 intrinsic IR.
No weakened fixed-point or byte-code oracle. No output atomicity,
no safe temp cleanup, no write-after-seal enforcement or immutable
publish. Not a security sandbox. Frozen 5x independent rival acceptance
still open. PRODUCTION NO-GO.

## S98 candidate — durable fsync, fchmod and close on native seal

Fork accepted S97 (CI 48773248769), keep exact S97 parser and
fileout provenance protocol. Replace only sealexe opcode34's machine
block from 72 to 112 bytes: require flag1, call existing checked
output flush, fsync(fd1) before granting execute permissions (retry
EINTR, otherwise return74), fchmod(fd1,0700) (retry EINTR),
close(fd1) without retry, then set flag2 and return0.
Closing the owned stdout fd1 ensures that any subsequent write8/
write64 buffered output cannot alter the sealed executable: flush
exits74 on EBADF. A subsequent valid fileout may deliberately open
a NEW exclusive output target, returning fd1 and flag1, and seal it
separately. Unlike ad-hoc O_CREAT mode0700, program output is 0600
until completely flushed/fsync-completed. This improves sealing,
but not crash-atomic publication: a crash immediately after chmod
before close could expose an executable, and stages remain as 0600
temp files. Executable trust and source authorization external.
Exact GNU-as 112-byte opcode with signed rel32 flush call pinned,
two exact native fixed points, unchanged previous native ELF parity,
source correctness/permission/no-clobber/closed-FD behavior, and
direct shell-free output execution under four configs.
PREPARED, no production release; independent 5x competitor gate open.

S98 exact accepted source 0d5a095917ce9b6f33b27a9f08c24753fdb9efab,
tree dd5a5a70539eb7d8b07fd56530ea7cabf25fa10a,
run 48773799340 GCC/Clang normal and ASan/UBSan Stage0/native
oracle 2/2 SUCCESS. Four configurations each 11 S98-specific
checks, four byte-for-byte unchanged ELF parity cases, six native
fixed-point rebuilds: totals 44/44, 16/16, 24/24 PASS.
The inherited S97, S96, S95, S94, S93 acceptance gates also run,
but are not counted as newly authored S98 tests. S98 exact matching
native builds in four configs: lexer 5400 B SHA256
ae56875a6123a7e06d7085498f0b9ab119cabc4a5e4c3baef556d579ac11108b;
parser 26712 B SHA256
f3654f01cdcfadca4c65813d1b35ace40e50b4ac70ec5a0c3a8c5eb3dc98d4d5;
emitter 44840 B SHA256
760dca8a43619303f044f1fd1442630d1e8d81c05793e93560b05b2bbcab4f95.
Total native compiler components 76952 B. Opcode34 sealexe 112 B,
strict machine/rel32 oracle PASS. Verified buffered stdout flush,
fsync(fd1) then fchmod(fd1,0700) then close(fd1); post-seal
write8/write64 returns 74 without changing sealed bytes; another
exclusive fileout successfully opens a new fd1 if deliberately used.
Four native STC driver compilations emit executable 0700 ELF and run
without chmod, shell, Python or C in runtime. Failures do not seal.
This is not atomic publish, durable directory metadata fsync, or
automatic temp cleanup; no arbitrary-file chmod, no 5x frozen GCC/
Clang/G++/Clang++/Rust acceptance. PRODUCTION NO-GO.

## S99 candidate: owned ELF atomically published without overwrite

Fork accepted S98, run 48773799340, source 0d5a0959....
S99 source-only STC parser/emitter and native driver. Main-only
publish[argv_index] opcode 35, 264 bytes Linux x86-64. Fileout
opcode32 grows 240 to 264 bytes. At entry fileout revokes previous
ownership low flag; bounded argv index is packed into upper 56 bits
of preexisting qword provenance state at [r13+8192], zero low flag.
Successful exclusive fileout sets low status 1; fsync/fchmod/close
sealexe moves status 1 to 2; publication sets status 3 (no replay).
Publish validates state2, bounded destination argv index and
single basename length 1..255/no slash; source is looked up ONLY
using the recorded argv index of the successful fileout.
The native block calls renameat2(AT_FDCWD,source,AT_FDCWD,dest,
RENAME_NOREPLACE=1), retries EINTR, with no unsafe rename fallback.
A destination collision, symlink, or directory never gets replaced.
After successful rename, openat(AT_FDCWD,'.', O_RDONLY|O_DIRECTORY|
O_CLOEXEC), fsync directory (retry EINTR) and close. On directory
fsync error after rename return74 despite visible final output.
Both basenames are in same cwd, no PATH interpretation or shell.
Does not prevent same-user external interference with source inode
between sealing and publishing; no general filesystem sandbox or
capability-bound inode publication.
New pure STC driver takes 11 argv: driver/framer/source/lexer/
parser/emitter/frame/tokens/ir/staging/final. Four STC native stages
write via fileout to stage and final compiler output staging,
sealexe fsyncs 0700 then closes and publish atomically renames to
nonexistent final destination. Three intermediate files remain
0600 without cleanup. Destination conflict leaves sealed staging
file mode0700, not silently deleted. No atomic rollback. External
publisher and crash-consistent multi-file transaction NOT claimed.
CI test independently pins both machine blocks to GNU-as SHA256;
requires no-overwrite under eight concurrent publishing processes,
symlink and traversal rejection, replays and invalid IR, exact
native ELF parity, 64KiB acceptance, full previous S98/S97...
regressions, normal GCC/Clang and sanitized Stage0.
PREPARED only; no production or independent frozen 5x claim.

S99 exact accepted source becfb54079ba4b7c80a667d6481e23dc9f0d49e5,
tree 192d074902a2d34322946bdab173d85ee6f01f0a,
CI run 48775607053 GCC/Clang normal plus ASan/UBSan native oracle
2/2 SUCCESS. Four configurations each 30 new atomic publication
tests, four no-fileout old binary parity checks, six native fixed
point rebuilds. Totals 120 new checks, 16 old binary parity, 24
self-rebuilds all PASS. Four matching component hashes:
lexer 5400 B ae56875a6123a7e06d7085498f0b9ab119cabc4a5e4c3baef556d579ac11108b;
parser 27040 B edd24e8c74df43b0087c0835fd8321cf542a8c71d790fd14b6de19d40515b75a;
emitter 46744 B 8f5591a1ac5c8017c5da0c2e40288d74befabed81acea50fe2e4e8099b952efc.
Components total 79184 B. Exact native fileout264 and publish264
bytecode verified against separately GNU-as assembled SHA256 including
fixed rel32 flush offset. RENAME_NOREPLACE=1 rejection, atomic eight
process collision (1 success, 7 deny), directory fsync and no replace
verified. Four directly executable final ELF outputs matched native
STC source compile oracle, runtime no shell/Python/C. Three 0600 stage
files retained; no automatic cleanup. This is not inode capability
anchored against same-user external interference. No main merge, no
independent 5x competitor gate acceptance. Production NO-GO.

## S100 candidate: ownership-bound temporary stage cleanup

S100 source extends accepted S99 with main-only dropout opcode36
(184 native x86-64 bytes), no pathname parameter. Only a stage
opened through fileout is eligible: low provenance byte status 1
(owned, still open) or 2 (owned and sealed), whose saved argv index
in the upper 56 bits is used to recover exactly that source path.
A successfully published output status3 or already removed stage
status4 cannot be unlinked. The syscall is
unlinkat(AT_FDCWD, saved_owned_basename, 0) with EINTR retry.
After unlink, status4 prevents duplicate cleanup; open "." as a
directory, fsync and close to persist directory metadata.
A fsync failure after unlink returns74 while file may already
be gone; unlink errors return66; unowned targets return65.
No general unlink command, no deletion of user-supplied arbitrary
path. Symlink/path replacement by hostile same-user processes
is still possible: this is NOT inode-capability security.
Native S100 STC driver uses dropout after opening each 0600
intermediate input fd0 (fd remains valid even after pathname
unlink). Thus successful compilation eliminates framed, token and
IR pathname artifacts; final sealed staging file is already renamed
to final via S99 no-replace atomics. On error, best-effort cleanup
attempts the last owned stage, while preserving original error code.
A collision at an existing final destination cleans sealed staging
and never overwrites the existing final. An existing stage file
rejected by O_EXCL remains unmodified/unlinked.
No external cleanup program, Python, Bash or C in runtime. Test
compiles S100 native lexer/parser/emitter from accepted S99, enforces
two exact native rebuilds, independently pins 184-byte GNU as
opcode SHA256, rejects invalid IR, validates no old binary drift,
tests full 64 KiB and source failure scenarios, zero visible temporary
files after successes and failures, and preserves unrelated files.
PREPARED; CI proof not yet available. No standalone release or
frozen fivefold competitor acceptance.

S100 final accepted source bf047c4e8c25b2297a3688e36734d2db43f7a985,
tree 34a43c63a67daf3cd0c93c59f0708885c4c2df09,
CI 48776261765 GCC/Clang normal + ASan/UBSan Stage0/native
2/2 SUCCESS. Four configs each 23 S100-specific checks, four
old no-dropout exact binary parity and six STC fixed point rebuilds;
combined 92/92 new checks, 16/16 old ELF parity, 24/24 rebuilds.
S99 and all prior gates also reexecuted, not reclassified as
additional S100 cases. Four identical component hashes:
lexer 5400 B SHA256 ae56875a6123a7e06d7085498f0b9ab119cabc4a5e4c3baef556d579ac11108b;
parser 27368 B SHA256 6123754778bcd745030c69fa3753c875aedc6a2f95c560f788b36df06daacdfa;
emitter 48024 B SHA256 b802d7198f20e0b4ffc187b2697c59ceb84aa8ff4bae5bb9e94a21ea2d7a7e81.
Native compiler total 80792 B. Exactly 184-byte native dropout
bytecode, machine SHA256 310f6083d8266fa9a2bd0bc7db7f1986fc74486909b533d912954cd5d7bfb5f2
verified independently against GNU as.
Main-only dropout can unlink only a saved, successfully created
fileout basename in state1 or sealed state2; state3 published and
state4 already cleaned reject. The unlinkat syscall retries EINTR;
a successful delete is followed by directory fsync and close.
The S100 native driver drops framed, tokens, IR only after parent has
opened each stage via filein; inherited fd0 remains valid when stage
pathname is unlinked. On successful 64 KiB and other compilations,
visible temporary artifacts count ZERO and final executable ELF
matches independent compiler output byte-for-byte. Error paths
(malformed and oversized source, pre-existing stage or final) do
not touch unrelated files or leak newly created stages in the test.
No runtime C/Python/shell and no repeated CI.
Caveat: same-UID external pathname replacement is not yet defended
with inode-bound O_TMPFILE handles. No arbitrary filesystem sandbox,
no portable standalone release, no independent frozen 5x competitor
achievement. PRODUCTION NO-GO.

## S101 candidate — native single-child pipe streaming

Fork exact accepted S100 (run 48776261765). Preserve existing
fileout / sealexe / publish / dropout instructions and the native
S100 file-based compiler driver. Add only a new native pipe path:
reserved main-only pipein[index] opcode37 and pipewait opcode38.
Input argv index checked unsigned <argc, unread parent input buffer
R15 must be zero, and at most one active pipe child is allowed.
Before forking, pipein flushes parent stdout through existing checked
helper. pipe2(O_CLOEXEC), fork, child dup2 pipe-write onto stdout
and execve original argv[index:] with unchanged environment and
original inherited stdin; parent closes pipe-write, dup2 pipe-read
onto fd0 and resets stdin buffering (r14/r15). No Bash, PATH lookup
or C runtime in generated native code. pipewait closes pipe FD0,
wait4 for EXACT saved child pid with EINTR retry, and returns exit
code 0..255 or 128+signal. A premature pipewait with unread parent
stdin bytes returns65 without consuming the active child, while
a second pipein/pipewait is rejected. Both preserve r10 register
homes through wait4, return74 on syscall errors and 66 if the child
execve fails. New 8-byte PID slot mapped at [r13+8200] ONLY for
programs with pipein/wait; absence of either instruction preserves
exact old executable bytecode including mmap size.
Intrinsic native size: pipein392 B (patched rel32 to existing checked
flush helper at offset41), pipewait144 B. Offline independent GNU-as
normalized SHA256 pinned in CI test: pipein
5b644b36f343e46c37d23a757b9e98574f245c81b086ffdb92fc10de1601a0f1;
pipewait
0d688878fa30540f58e31b3ee2acad0a48b7fb2d24de80689df2b704fc4d2129.
CI includes exact native STC fixed point, old ELF parity,
empty/binary/131072-byte streams through a real child with no
named intermediary, invalid path, buffered-input/duplicate-child/
early-wait recovery, child status and independent ELF publication
using data arriving via native pipe. This is groundwork toward
a full four-stage pipe compiler driver, NOT proof of a zero-temp
pipe architecture yet. Existing S100 file pipeline remains
production NO-GO. No inode-capability safety claim; no 5x rival
performance acceptance. PREPARED until verified CI.

S101 exact accepted source 4b9981541dec2524ce0a3dd9aecb7d894d5bfe23,
tree 54b5d8c841febd8022c9ba13e06554471c6f4050, CI 48777390795
GCC/Clang normal and ASan/UBSan native oracle 2/2 SUCCESS.
Each configuration: 40 newly defined pipe checks, 5 exact
legacy no-pipe ELF parity, 6 native fixed point rebuilds after
one initial bootstrap transition. Totals 160/160 new checks,
20/20 exact old ELF parity, 24/24 self-rebuild. Inherited S100
gates executed but not counted as new cases.
Four configurations exactly match native component SHA256:
lexer 5400 B ae56875a6123a7e06d7085498f0b9ab119cabc4a5e4c3baef556d579ac11108b;
parser 28024 B 7f649757e54aa73902e160355b8e76f3aa287552ae390b9ef7b14033b0ced14e;
emitter 51824 B 8f6f18f0158cbf1e3e216523ffeb1a04b9d3d0644274e15b93a108dfd01ba51b.
Total S101 native compiler 85248 bytes. New x86_64 pipein
392 B and pipewait144 B machine-code oracles with rel32 helper
patch, independent GNU as SHA256 match. Native pipe2(O_CLOEXEC),
fork/execve without PATH or shell, parent reader fd0, checked
unread input and single-child guard, wait4(EINTR retry) and
child-exit propagation all PASS. Each of four configs streamed
373142 bytes total over 17 sizes including 131072 bytes max;
no named child-output intermediate. A native STC pipe relayed a
valid independent ELF, which was sealed and atomically published
and then directly executed, with no runtime Bash/Python/C.
Still one pipe child per program; full framer->lexer->parser->
emitter in-memory streaming graph NOT YET accepted.
Input pipe life and child PID slot use conditional mmap +8,
leaving no-pipe binary bit-identical. External attacker inode
replacement not solved by name-based prior stages. Production
NO-GO; independent frozen 5x performance competitor ledger open.

## S102 candidate: four native programs, zero named stage files

Fork accepted S101 single-child pipein[1] and pipewait primitives.
Rather than expanding the PID map to support four children per
process, four STC processes each independently create exactly
one child pipe. New pure STC driver argv:
[driver,wrapped_emitter,wrapped_parser,wrapped_lexer,framer,
 source,staging,final]. Driver exclusively opens stdout staging,
spawns wrapped emitter, seals and publishes after complete success,
and drops owned staging on error. Wrapped emitter calls pipein[1]
to spawn wrapped parser, parser calls pipein[1] for wrapped lexer,
lexer calls pipein[1] for native source framer. Each reads the
ordinary framed/token/IR input stream directly from its pipe FD0,
performs unchanged STC transformation and pipewaits for its child.
Data flow is source framer -> lexer -> parser -> emitter -> ELF.
All framed/token/IR streams use anonymous kernel pipes; there are
no named framed/token/IR stage files. Each wrapper uses one child
per process with no shell, Python, C or PATH lookup at runtime.
Final ELF is fsync/fchmod0700/close sealed, renameat2 no-replace
published, and directory fsync committed. A failed stage must not
publish final, and driver dropout removes its owned staging.
Compiler components built from S101 exact native selfhost code.
Parser has the precise 31-local limit; reuse its existing err
slot for pipe startup, while lexer/emitter delay first input64
read until after successful pipein, without extra locals.
Known limitation: an error stopping a consumer before consuming
all pipe data can leave child unreaped before consumer exits;
therefore fail-closed publishing is tested, not a universal
reaping guarantee. No inode ownership hardening or full sandbox.
Test exact native ELF matches accepted S101 independent codegen,
64KiB source, invalid input and executable failures, existing
final collision, no intermediate stage files; GCC/Clang regular
and sanitized Stage0 must pass before S102 acceptance. Separate
frozen 5x rival ledger remains open. PREPARED.

S102 exact accepted source 6e2cb27833e1e03c8228cf95050db0ee90719816,
tree 665a02f22289a0f018608ccb214b4bce6caf18ae, CI 48778298518
GCC/Clang normal and ASan/UBSan native oracle 2/2 SUCCESS.
Four configurations: each 15 newly defined native pipe-chain
checks and 7 independent exact ELF matches; aggregate 60/60
checks, 28/28 native ELF matches. S101 inherited tests also PASS;
no extra counts were invented. All four configs identical native:
wrapper lexer 5968 B SHA256 eb120c6c0a8525c48a65248b58b1e5176685f1683238b9305f03036dafd69a23;
wrapper parser 28584 B SHA256 858cfc7b58607bd8b1cc269181a11a19e223a34af42b1ebf49d047b32bc7a78a;
wrapper emitter 52416 B SHA256 0322b89c97fdcad20a7d88a7467691d2ffd22375a1c473b8158732f5f71b9fdf;
native driver 1680 B SHA256 9323a99300ddf8d1a90b78a99aa365cd133802e23a699f1658afd2df0ca3e286;
native framer 1704 B SHA256 db7c5235430dbe3903381b544683956da365d0fe54c2f8389005c612b38c2935.
Total S102 native compiler worker components 86968 B
(5968+28584+52416), driver+framer 3384 B.
Nested single-child processes are framer->lexer->parser->emitter
with anonymous pipe2(O_CLOEXEC) data handoff at each adjacent
stage, no framed/token/IR named artifacts, and no shell/Python/C
at runtime. Driver creates a 0600 exclusive staging ELF, sealexe
fsync/fchmod0700/close, and publish renameat2 no-replace with
directory fsync. No remaining intermediate stage name after
success or failure in tested scenarios. Seven final ELF outputs
match independent accepted S101 native compiler byte-for-byte,
including 64KiB valid source. Bad syntax/source size, missing
compiler workers, destination collision and invalid driver argc
fail closed without publishing or overwriting existing targets.
Earlier S102 run 48778061620 failed parser65 compiling lexer
wrapper because nested exit inside an if was unsupported by STC.
Corrected by guarding the initial input64 with if err==0, preserving
top-level-only exit. Final exact CI success.
Caveats: no rigorously proven full reaping of early-failing children
after premature unread-input guard, no inode-capability binding to
defeat same-user pathname replacement, no cross-filesystem publish,
and no frozen external 5x competitor performance acceptance.
Production remains NO-GO; main unchanged; no duplicate CI.

## S103 candidate — paired native STC S100 files versus S102 pipes

Use exact accepted S102 native wrapper workers and S100 native
file-staging compiler, both generated by STC with no runtime
Python/Bash/C. Source profiles are tiny (7 B), 4 KiB padded,
64 KiB padded, and computation-heavy valid STC. For each profile
and each compiler runner GCC or Clang, execute 5 warmup pairs
and 21 measured pairs, random-interleaved engine order seeded
deterministically, using an identical source and fresh destination.
Time entire native subprocess compile+fsync+renameat2 publish
wall-clock using monotonic perf_counter_ns. Confirm byte-for-byte
binary equality with independently compiled accepted S101 ELF
before recording each sample. Include process launch overhead
as actually observed, but exclude source creation, verification
and harness cleanup from timed region. Emit median/p95 etc from
existing stats utility and explicitly compute median S100/S102
ratio. 4 profiles * 21 pairs * 2 engine choices =168 timed
native compiles per runner, plus 40 warmup compiles; two
runners measure independent curves. Run full S102 correctness
regression in normal and ASan/UBSan Stage0; timing is enabled
only for normal since ASan perturbs Stage0 bootstrap.
This measures internal pipeline architecture, NOT GCC/Clang
compiler executable speed, and does NOT satisfy external frozen
5x Rust/GCC/Clang/G++/Clang++ rival conditions. No source/compiler
feature changes or release. PREPARED; CI evidence required.

S103 exact accepted source 7e1a067227c0d4169f5dfa1230d4fddee741cb11,
tree 4c02b001be163ed7721c8af4389cc2196e0ea570,
CI run 48778813599 GCC/Clang normal and ASan/UBSan S101/S102
correctness regressions 2/2 SUCCESS. Distinct paired performance
procedure: Intel Xeon 6975P-C, two independent GCC/Clang CI
runners. Each of 4 profiles (tiny7B, padded4096B, padded65536B,
compute53B) 5 randomized warmup pairs then 21 randomized
measured pairs, each run measuring entire native STC compilation,
fsync and no-replace publish via perf_counter_ns. Full ELF output
is independently checked byte-for-byte against accepted S101
before every sample is accepted; timing excludes that validation.
Per runner: 168 timed native compile invocations, 40 warmups.
Across both: 336 timed invocations, 80 warmups, no skipped or
mismatched ELF. Median ns, original S100 named-stage vs native
S102 pipe chain and exact ratios:

profile         GCC file ns  GCC pipe ns GCC ratio
tiny7           1387659      943058      1.4714461
4KiB            1452717     1003006      1.4483632
64KiB           2058682     1553277      1.3253798
compute53       1417255      981536      1.4439155

profile         Clang file ns Clang pipe ns Clang ratio
tiny7           1438404      976188      1.4734908
4KiB            1455474     1021215      1.4252376
64KiB           2148700     1608456      1.3358774
compute53       1438172      998436      1.4404248

All 8 paired median ratios favor S102 (about 1.33x..1.47x).
This is an internal native STC pipeline architecture comparison
with process launch included. It is NOT native GCC/Clang/G++/
Clang++/Rust compiling the same frozen source at 5x, so it
does not satisfy frozen competitor acceptance. Performance
on other AMD/Intel machines remains unmeasured. No compiler
or language source changes in S103, only independent CI oracle.
Main still frozen and production NO-GO.

## S104 candidate — complete native pipe drain and child reaping on error

Fork accepted S102 nested native pipe graph, preserving accepted S101
native pipein and pipewait instruction bytecode. Three pure STC
worker wrappers changed, leaving core language/native syscalls
untouched. Each wrapper remembers if its initial pipein[1]
successfully started a child (lexer/emitter use local pactive;
parser uses an enclosing if because its 31 locals are filled).
When processing fails after successful pipein, read input8 until
EOF to drain the remaining kernel pipe and release backpressure.
After EOF ALWAYS call pipewait for that precise child. On success,
propagate waited child status; on failure preserve original error
and do not mask it. If pipein failed at startup, NEVER read
original stdin or call pipewait without an active child.
Purpose: avoid failed parsers leaving children blocked on writes
or killed by SIGPIPE without orderly wait. No new opcodes,
no changes to accepted S101/S102 originals, no kill tree mechanism.

Independent S104 test compiles all three STC wrappers using
accepted S101 compiler; verifies seven previous correct native
four-stage ELF cases remain exact, along with bad/oversize cases.
Additionally 12 native child producers write a deliberately
invalid first 64-bit header and 262144 additional bytes, then
ONLY AFTER all writes create their own unique completion marker
using STC fileout[1]. Each wrapper returns 65, marker must
contain X, proving producer was not prematurely interrupted or
stalled before completing its output; source explicitly calls
pipewait, but this is not an independent wait4 syscall trace.
For each wrapper, stdin is kept open deliberately during invalid
initial pipein argv test, asserting immediate 65 instead of hang.
All tests use GCC and Clang regular plus ASan/UBSan Stage0 with
the exact native oracle, no named frame/token/IR files.
This is not inode capability security, a general filesystem
sandbox or full production process-supervisor acceptance.
External frozen 5x compiler competitor target remains open.
PREPARED until exact CI success.

S104 exact accepted source 0e126d08e92b3f59dd5f6e33f011733dea82c306,
tree 7aa1979c6ec424f53862b455b5dea941107c3746, CI 48780042297
GCC and Clang each normal and ASan/UBSan Stage0/native execution
2/2 SUCCESS. Four configs each 25 new S104 failure-path
checks, seven byte-identical ELF outputs versus accepted S101
compiler, 12 successful completion markers from an invalid-header
then 262144-byte native producer, and 3 original-stdin-open
invalid-pipein startup checks. Totals: 100/100 new checks,
28/28 exact ELF comparisons, 48/48 child completion markers,
12582912 native error-stream bytes across 4 configs.
S102 and earlier inherited regression gates also executed; not
added to new check totals. Every config produced exact identical
components: lexer 6264 B SHA256
81a074aa5e9a777a702f0baa19be571f2bc4d4c6d1d7d60d1fd70b45d95510ad;
parser 28840 B SHA256
2dac66388681f01a9288726e16f9273aceb1a070dfe6903e555177b14ff41de0;
emitter 52704 B SHA256
38d34a844460b47ae14047b4cf09ab4fdf3f15dd62aa2f8d1c30ee322ba68681;
driver 1680 B SHA256
9323a99300ddf8d1a90b78a99aa365cd133802e23a699f1658afd2df0ca3e286;
framer 1704 B SHA256
db7c5235430dbe3903381b544683956da365d0fe54c2f8389005c612b38c2935.
Worker components total 87808 B; with driver/framer 91192 B.
S104 has no core emitter/parser opcode change: STC wrapper sources
drain residual pipe input to EOF after processing failure, then
call pipewait for the actual started child. On failed initial pipein,
original stdin (kept open during tests) remains untouched.
The completion-marker test confirms full producer output occurred
before wrapper returned even under backpressure, but there was no
independent syscall trace of wait4; do NOT claim complete process
supervision under external signals or stuck/malicious children.
Failed processing errors retain precedence; successful processing
propagates child status. Native STC pipeline remains shell/Python/C
free in runtime. No inode capability binding or frozen external
5x competitor acceptance. Production NO-GO.

## S105 candidate — two-generation exact native STC pipe selfhosting

Fork fully accepted S104 fail-closed pipe wrappers, including their
normal and sanitized GCC/Clang Stage0 oracle. New independent test
keeps the exact accepted S101 compiler as the initial bootstrap seed
and uses that native compiler ONCE to build a five-component STC-only
four-stage pipe compiler: reaping lexer, reaping parser, reaping
emitter, STC native driver and STC native framer. The S104 wrapper
sources remain unchanged for the S105 test. Unlike earlier S102
validation on small representative programs, this test uses the
FULL compiler implementation sources as inputs to the pipe graph.

Generation 1: execute the real pure STC native driver and anonymous
pipe workers to recompile each of these five STC source files, obtain
five 0700 ELF outputs, and independently compare byte-for-byte
against the five seed binary bytes and SHA256. The driver uses
fileout to stage, sealexe fsync/fchmod/close, publish renameat2
NOREPLACE, and leaves no stage or frame/token/IR named files.
Generation 2: use only generation1-produced native compiler worker
binaries to rebuild all five components again; compare exact bytes
with seed and generation1; no GCC/Clang/native C/host Python/Bash
calls are made by the generated executable pipeline at RUNTIME.
After second generation run the second-generation driver/compiler
on a new independent STC program, execute its ELF and verify byte
output, fail closed on malformed syntax, and reject pre-existing
final output without losing the file. Per normal/sanitized runner
10 exact compiler-component rebuilds plus a new program and
negative tests. The Python test harness controls paths/comparisons;
the native compiler runtime does not call it. Bootstrap still
depends on initial Stage0 C, so do NOT claim a fully seedless build.
No production release, inode-capability binding, or independent
frozen GCC/Clang/G++/Clang++/Rust 5x competitor credit. PREPARED;
only promote after exact CI.

S105 exact acceptance source a15f309ddfd64a135d7d16d8ade98ea82e92a04f,
tree 71c6a9299d299e42a75681f5320f66bed2d78ab8, GitHub run 48780589132
GCC/Clang normal + ASan/UBSan exact native STC oracle 2/2 SUCCESS.
Each of four configs: five full compiler components reconstructed
with a genuine native STC-only four-stage pipe chain at generation1,
then all five rebuilt by generation1-produced compiler at generation2,
all exact matching initial accepted binary hashes (10/10 per config).
Total 40/40 exact component SHA256+ELF comparisons, 52 full native
compiler invocations (13 per config: two five-component cycles,
one independent new source, malformed program, existing final
collision), plus inherited S104 and earlier acceptance checks.
Generation2 compiles and executes independent native STC program,
byte-exact output; malformed program and preexisting destination
fail closed and do not leave staging file. No framed/token/IR
named stage files at any point, final executable mode0700.
Every tested config has precisely matching components:
lexer 6264 B 81a074aa5e9a777a702f0baa19be571f2bc4d4c6d1d7d60d1fd70b45d95510ad;
parser 28840 B 2dac66388681f01a9288726e16f9273aceb1a070dfe6903e555177b14ff41de0;
emitter 52704 B 38d34a844460b47ae14047b4cf09ab4fdf3f15dd62aa2f8d1c30ee322ba68681;
driver 1680 B 9323a99300ddf8d1a90b78a99aa365cd133802e23a699f1658afd2df0ca3e286;
framer 1704 B db7c5235430dbe3903381b544683956da365d0fe54c2f8389005c612b38c2935.
Full five-component native runtime total 91192 B.
Runtime is native STC only, no C/Python/Bash after accepted seed;
harness Python and Stage0 bootstrap C are still part of the
initial build setup, NOT a seedless STC build claim. External
frozen 5x GCC/Clang/G++/Clang++/Rust work remains independent.
Security limitations: no inode fd-bound publication, external
untrusted executable pathname allowlisting or proof of killing
stuck child under all signals; production NO-GO.

## S106 candidate — paired whole-compiler native STC speed comparison

Fork accepted S105 two-generation selfhost native pipeline, and
S100 accepted native file-staged pipeline, without altering any
compiler/STC source. Dedicated exact-output Python oracle measures
five actual existing STC source files that BOTH S100 and S105 can
compile: S100 lexer, S100 parser, S100 emitter, S100 driver and
native STC framer. Time the full native compiler subprocess,
including startup, 0700 sealexe fsync/fchmod/close, atomic
renameat2 NOREPLACE and directory fsync. Use S100 native filesystem
driver for baseline and exact accepted S105 generation2 selfhost
native pipe worker graph for candidate. For EACH of five source
profiles and EACH GCC/Clang runner: five warmup PAIRS and 21
measured PAIRS of interleaved randomized order with deterministic
seed. 5*21*2 =210 measured native executions per runner plus
5*5*2=50 warmups, 420 measured and 100 warmups across both.
Every single generated final ELF verified byte-exact against
independently built S100 compiler ELF, with no named intermediate
or staging files remaining, before sample inclusion. Exclude
source setup, ELF verification and cleanup from timed duration.
Record medians and p95 nanoseconds per engine and S100/S105 ratio;
do NOT pretend these are external GCC/Clang optimizing compilers.
The C Stage0 bootstrap remains only harness preparation, not
native runtime. S105 full selfhost correctness and security tests
also rerun for regular and ASan/UBSan stages but timing only during
normal Stage0 runner, to keep timing free from sanitizer startup
distortion. Production NO-GO, no frozen 5x GCC/Clang/G++/Clang++/
Rust competitor acceptance, no inode-bound publication security.
PREPARED; CI evidence required.

S106 exact accepted source 1d6a0a32796873668bed0271a7ea1b17e97811c3,
tree f06cc4b0c0d4adbc0b89326c024e56a3e7cd8a66, run 48781040737
GCC/Clang normal and ASan/UBSan Stage0/native CI 2/2 SUCCESS.
Each runner: five true STC compiler sources (S100 lexer2806 B,
parser16116 B, emitter22494 B, driver682 B, framer565 B); 21
measured randomized interleaved pairs and five warmup pairs per
profile. Per runner 210 measured native compiler process invocations
and 50 warmups; 420 measured and 100 warmups across two runners.
All emitted ELFs exactly match independently compiled S100 output,
including sealed 0700 publish, with zero leftover temp stage names.
S100 disk-file staging baseline vs generation2 S105 native pipe
pipeline, each timed over full process startup, compile, fsync
and atomic publish, excluding harness output verification.
IMPORTANT: GitHub GCC and Clang runners are NOT the same CPU.
GCC hardware AMD EPYC 9V74 80-Core Processor, Clang hardware
Intel Xeon 6975P-C, therefore do NOT attribute inter-runner
differences to compiler choice alone.

GCC on AMD, median nanoseconds file / pipe, ratio:
lexer 2625737 / 1720957 = 1.52574236
parser 3409806 / 2309298 = 1.47655521
emitter 3999840 / 2750190 = 1.45438679
driver 2027270 / 1372131 = 1.47746097
framer 2118325 / 1407433 = 1.50509829
GCC 5/5 real-source profiles faster on S105 pipe.

Clang on Intel, median nanoseconds file / pipe, ratio:
lexer 1586833 / 1150778 = 1.37892191
parser 2520667 / 1810063 = 1.39258523
emitter 2817795 / 2086146 = 1.35071802
driver 1410998 / 1011028 = 1.39560724
framer 1461458 / 1021641 = 1.43050054
Clang 5/5 real-source profiles faster on S105 pipe.
GCC+Clang 10/10 medians favor S105 pipe, 1.35x-1.53x.
No changed compiler algorithm, no new intrinsic or source-code
performance optimization beyond adopting previously accepted
four-stage pipe architecture. As with S103, these results are an
INTERNAL STC file-versus-pipe runtime comparison; they do NOT
satisfy independent frozen V110/V117 5x GCC/Clang/G++/Clang++/
Rust benchmark acceptance. Production NO-GO, inode-bound
publication not yet accepted, main unchanged.

## S107 candidate — anonymous inode-bound ELF publication

Fork accepted S106 and S105 native selfhosting, preserve all old
S100/S101/S104 fileout/pipe/spawn/sealexe/publish/dropout bytecode.
New main-only intrinsic tmpout (opcode39, 264 native x86_64 bytes)
and pubtmp[argvindex] (opcode40, 288 bytes). tmpout checks that
the provenance state is initially zero and that its saved FD slot
is empty; flushes pending stdout through accepted checked helper;
openat(AT_FDCWD,".", O_TMPFILE|O_WRONLY|O_CLOEXEC,0600).
fcntl(F_DUPFD_CLOEXEC, minFD=3) retains a *separate anonymous
inode handle* in dedicated mmap state [r13+8208]. The open fd is
then moved onto stdout using dup2, or if openat returns FD1
directly, its FD_CLOEXEC flag is cleared by fcntl F_SETFD=0 so
emitter child inherits stdout. This handles stdout-closed corner.
All EINTR-retry steps are explicit; failures close opened handles
and return 74, unsupported filesystem returns failure rather than
falling back to vulnerable pathname-based staging.

Old sealexe opcode34 uses owned provenance byte1 to fsync stdout,
fchmod 0700 and close FD1; saved CLOEXEC temp inode FD remains
held in parent with status2 and no discoverable staging pathname.
pubtmp validates argv target index, single basename 1..255/no
slash and status2. It loads exactly the saved FD from mmap
[r13+8208] and linkat(fd,"",AT_FDCWD,target,AT_EMPTY_PATH=0x1000)
with EINTR retry. Existing path/symlink cannot be replaced
(linkat returns EEXIST, maps to error66). Successful link marks
status3, closes saved FD, opens "." as directory and fsyncs
directory metadata (with EINTR retry) before returning 0.
Any later publication fails status check65. On process exit
after a failure before successful linkat, the unlinked inode
is automatically reclaimed by kernel when final saved FD closes.
This eliminates stage pathname identity substitution in the
new driver, but is NOT a general sandbox or protection against
another same-user process accessing the final published file.

New native STC driver receives 7 argv:
driver, wrapped-emitter, wrapped-parser, wrapped-lexer, framer,
source, final. tmpout -> spawn[1] whole anonymous pipe compiler
graph -> sealexe -> pubtmp[6] -> exit; there is NO staging basename
argument and no framed/token/IR named files. Old native S105
path-based staging driver remains unchanged and fully testable.
Conditional mmap allocation [r13+8208] for fd used only when
opcode39 or40 is present, so old generated ELF should remain
byte identical. Pipe PID slot [r13+8200] remains separate.
The new native compiler parser/emitter are written in STC;
Stage0 C remains initial seed only. Test gates include exact
independently GNU-as assembled machine-code SHA256 (264 and
288 bytes, dynamic rel32 normalization), old output binary parity,
STC self-rebuild, standalone inode lifecycle, FD1 closed corner,
malformed basename and symlink collision, eight contending
anonymous inode publishers with exactly one winner, full STC
four-stage pipe compile, 64 KiB accepted source, failed input
and existing final non-overwrite. GCC and Clang normal plus
ASan/UBSan test matrix. No external frozen 5x competitor
credit, no production release. PREPARED for CI.

S107 exact accepted source fadbf991e0217357412f4a13068949d92deef4dd,
tree 0a00e65ea50f955b4e3da843ebbd8d5b900d58c7,
CI 48783307169 GCC/Clang normal and ASan/UBSan 2/2 SUCCESS.
Per config 34 new inode-output tests, five legacy exact ELF
parity cases and six exact native rebuilds. Combined 136/136
new checks, 20/20 old binary byte parity, 24/24 self-rebuilds,
16/16 real native pipe output ELF matches. Source and compiled
component hashes identical across all four configs:
lexer 5400 B ae56875a6123a7e06d7085498f0b9ab119cabc4a5e4c3baef556d579ac11108b;
parser 28680 B 37152e81de47bc28f1032803e99c51207bcd1b2ea7c762ee17c85372db0206bd;
emitter 55720 B 41245c196073ed5d0886c9a42d95dde7f5a8954608395a87e9dc14c2efe9bd5b;
total 89800 B. tmpout opcode39 exactly 264 bytes,
pubtmp opcode40 exactly 288 bytes, independent GNU as SHA256
normalized rel32: 29e2b6c4335c5b0d07b3f91280e45733aaf092aae3411d28e246021d0984d06c
and 967f7cb57874d2e28fb03f6f670871d84f0fd44b5339669ae9a0f7352a793dda.
tmpout opens anonymous O_TMPFILE under current directory, retains
FD>=3 with F_DUPFD_CLOEXEC at mmap +8208, dup2/FD1-CLOEXEC
handling; sealexe checks provenance and fsync/fchmod/close FD1.
pubtmp allows only verified saved inode FD in state2, links via
linkat AT_EMPTY_PATH into a never-replaced final basename, then
fsyncs directory. No named staging file exists even during compile;
kernel reclaims unlinked anonymous inode on failed processes.
Eight concurrent calls exactly one success and seven EEXIST 66;
old stdout mode preserved, sealed final 0700, target symlink and
preexisting path protected, malformed and oversize sources fail.
Filesystem O_TMPFILE support required; lack of support is error,
not an insecure pathname fallback. Not a general file sandbox,
not protection against a same-UID process changing the published
directory after commit. Stage0 C remains an initial bootstrap
dependency; native compiler runtime shell/Python/C free.
Initial CI 48782685588 failed stale tmpout machine signature test,
fixed in 48782906286; that run failed a reused S97 unsealed fixture
name. CI 48783115067 then failed an inherited stage_ fixture
collision. Final successful 48783307169 fixes fixture isolation;
all corrections were test-only, core S107 STC source unchanged.
External frozen competitor 5x remains open. Production NO-GO.

## S108 candidate — real-source exact STC anonymous-inode overhead benchmark

Compare accepted S105 pure native STC four-stage pipe driver
using a named exclusive staging file versus accepted S107 native
pure STC O_TMPFILE saved-FD/AT_EMPTY_PATH publishing driver.
Both compile the same five REAL STC compiler sources, including
lexer2806 B, parser16116 B, emitter22494 B, driver682 B and
framer565 B. On each GCC or Clang CI runner: 5 warmup pairs
then 21 measured pairs for each of five profiles, deterministic
shuffled engine ordering, fresh final name for every execution,
perf_counter_ns timed end-to-end native child process startup,
compiler execution, fsync/fchmod/close and atomic no-replace
directory publish. No Python, Bash or C invoked by generated
compiler runtime. Source staging, independent exact output ELF
verification and final cleanup are outside timed region.
Every resulting ELF must match independent S107 native compiler
output byte-for-byte, be mode0700, and leave zero intermediate
stage names. Per runner 210 measured native executions plus
50 warmup executions, two runner totals 420 and 100.
Report medians, p95 nanoseconds, named-stage/anonymous ratio;
do not suppress a slowdown if one exists. CI machines may have
different CPU models, so compare each paired runner separately
and record hardware. Inherited full S107 security, 136/136
checks, two-generation S105 selfhost and ASan/UBSan correctness
must remain PASS. This is internal STC architecture comparison,
not GCC/Clang/G++/Clang++/Rust independent frozen 5x acceptance.
No new compiler or runtime opcode source changes, no release
claim, production remains NO-GO. PREPARED for CI.

S108 exact accepted source 523e644af6b107d6bba01eda96ebe5543ec2bedc,
tree da8311b0093ad588d7c39ca14ecd17381721c2a2,
GitHub run 48783778117 GCC/Clang normal+ASan/UBSan 2/2 SUCCESS.
Paired exact-output comparison of accepted S105 native STC
named exclusive staging/publish driver vs S107 native STC O_TMPFILE
saved inode fd and pubtmp AT_EMPTY_PATH driver. Five true compiler
source profiles: lexer 2806B, parser 16116B, emitter22494B,
driver682B, framer565B. Per runner 21 measured pairs and five
randomized-order warmup pairs PER profile; total 210 measured
and 50 warmup native compilations per runner, 420 measured
and 100 warmups across both runners; 520/520 byte-exact ELF
outputs 0700 and zero named stage residuals. Measurement
includes process launch, full compiler chain, fsync and atomic
directory publish, but excludes harness source setup, output
comparison and cleanup.

GCC AMD EPYC 9V74 80-Core, medians ns named / anonymous, ratio
(named/anonymous, >1 means anonymous faster):
lexer 1450602 / 1450623 = 0.99998552
parser 2236709 / 2252021 = 0.99320077
emitter 2322917 / 2342577 = 0.99160753
driver 1392957 / 1354971 = 1.02803455
framer 1335932 / 1340489 = 0.99660049
GCC 1/5 profiles favor anonymous; others near parity.

Clang AMD EPYC 7763 64-Core, medians ns named / anonymous:
lexer 1873973 / 1929287 = 0.97132930
parser 3124816 / 3055547 = 1.02266992
emitter 3166714 / 3117092 = 1.01591932
driver 1719365 / 1741419 = 0.98733562
framer 1711030 / 1681836 = 1.01735841
Clang 3/5 profiles favor anonymous. Combined 4/10 medians
favor anonymous, 6/10 named. Differences by ratio roughly
0.9713..1.0280 (about -2.87% to +2.80% advantage of anonymous,
depending on profile), no unsupported overall speedup claim.
GCC/Clang machines differ, so effects of compiler versus CPU
cannot be isolated with these CI runner observations alone.
Not independently frozen V110/V117 GCC/Clang/G++/Clang++/Rust
competitive 5x acceptance. No algorithm changes in S108;
production NO-GO, main frozen, external performance gate open.

## S109 candidate — native anonymous inode crash and failure matrix

Fork accepted S107 exact native STC tmpout and pubtmp and accepted
S108 throughput oracle. No compiler opcode source changed.
New independent Linux x86-64 test-only host module
test_stc_seccomp_faults.py installs kernel seccomp-BPF in child
preexec_fn with PR_SET_NO_NEW_PRIVS, architecture check,
syscall/arg-specific deny; it is NOT linked into generated
compiler runtime, and no LD_PRELOAD/glibc syscall interception
is relied upon. Filters target openat O_TMPFILE versus openat
O_DIRECTORY, fsync stdout FD1 versus fsync directory FD,
fchmod FD1 and linkat syscall. Supports injected errno or kernel
SIGSYS termination. Assert no named stage files ever appear.
Genuine native STC generated executables must fail CLOSED before
linkat for O_TMPFILE unsupported(EOPNOTSUPP), ENOSPC, EACCES;
fsync EIO/ENOSPC; fchmod EPERM; linkat EIO/EEXIST/ENOSPC.
Once linkat succeeds, directory-open or directory-fsync errors
must report failure74 while final output may already be VISIBLE;
disk durability is NOT proven by mere target visibility.
Existing final file contents and permissions must remain intact
under all attempted mutations, including post-publish injection.
Sudden kill via syscall seccomp SIGSYS during pre-publish and
post-publish phases, plus genuine external SIGKILL during native
blocking input after tmpout and after successful publication,
must not create a partial visible final file before linkat.
A full genuine native framer->lexer->parser->emitter->O_TMPFILE
driver is also tested under six independent syscall denials,
not just tiny hand-written generated programs.
The test still inherits full S107 136 new checks, 20 exact ELF
parity and native fixed points in normal GCC/Clang and sanitized
Stage0 configurations. Failure analysis does not grant
system-wide durability, recoverability under power loss, or
resilience to malicious same-UID process manipulation of
published names. No generalized native process supervision.
Production remains NO-GO. No frozen external 5x rival credit.
S109 PREPARED; exact CI acceptance required.

S109 exact accepted source 271070f539cc7d007413d2c9f5c867651f68d081, tree ae7c4016d8e91e490656e4aa61225b2e7fa2c2ba,
CI 48785554834 GCC/Clang normal and ASan/UBSan Stage0/native
2/2 SUCCESS, 4 independent configs. Each config 31/31 new true
kernel fault cases, four-config total 124/124 PASS. The full
inherited S107 security selfhosting acceptance reran successfully:
136/136 earlier tests, 20/20 old exact ELF parity, 24/24
self-rebuilds across four configs. No new compiler language/opcode
source changed; this is an independent fault hardening gate.

Actual test evidence each config:
9 pre-link syscall errno injections fail closed without visible
filename (O_TMPFILE EOPNOTSUPP/ENOSPC/EACCES; seal fsync
EIO/ENOSPC; fchmod EPERM; linkat EIO/EEXIST/ENOSPC).
2 after-link directory-open/fsync errno injections return74
while an already-linked 0700 output remains visible. A visible
file is NOT proof of directory durability after injected fsync
failure, and clients must treat status74 as ambiguous
publication state. Existing target exact bytes/mode0600 are
preserved in 6 injected failure scenarios. 6 native SIGSYS
fatal seccomp trap phases, including two post-link, correctly
distinguish absence before linking versus visible final after.
Two real external SIGKILL tests: one after kernel O_TMPFILE
allocation while the child is blocked reading stdin with live
anonymous fd and no final output, another with published 0700
final while blocked; verified expected visible filesystem state.
Six real full framer/lexer/parser/emitter driver fault injections
verify the same contract, not just synthetic opcode examples.

Independent test-only BPF seccomp filters install via
PR_SET_NO_NEW_PRIVS and PR_SET_SECCOMP in preexec_fn; production
compiled STC executables still use native syscalls, no
LD_PRELOAD/C/Python/shell dependency at runtime.
Important S109 test-only correction: directory fd may reuse FD1
after sealexe closes stdout, so seccomp filters differentiate
directory fsync from seal fsync by exact pubtmp ELF syscall
instruction return address, computed from PT_LOAD ELF phdr.
Verified in GCC and Clang ordinary and sanitized Stage0.
Earlier S109 runs 48785131969 and 48785437874 FAILED due to
fault-harness FD/IP mistakes and an incorrect ELF magic literal;
they are not accepted. Source exact CI 48785554834 is PASS.
This does not guarantee safe shutdown of permanently stuck child
processes, fsync under real sudden power loss, actual unsupported
filesystems beyond injected errno, or same-user post-publication
directory interference. No GCC/Clang/G++/Clang++/Rust frozen 5x
credit. main remains frozen. Production remains NO-GO.

## S110 candidate — exact native STC vs five independent compiler rivals

After S109 full kernel fault test acceptance, the next priority is
independent performance analysis, not another intra-STC benchmark.
S110 test uses the REAL S107 native pure STC selfhosting driver
with O_TMPFILE, nested four-stage STC workers and native pubtmp,
compiles three existing arithmetic STC workloads (branch, chain,
dual) as native executable ELF. Confirms exact ELF equality
against independent accepted STC lexer/parser/emitter.
The same runtime-input 64-bit wrapping semantics is generated for
five independent external baselines: C GCC -O3 -march=native,
C Clang -O3 -march=native, C++ G++ -O3 -march=native,
C++ Clang++ -O3 -march=native, Rust rustc -C opt-level=3
-C target-cpu=native. External compiler binaries are benchmark
rivals only, never the FIRIN compiler or native STC production
runtime. Enforce all compilers present or return FAIL, not SKIP.
3 workloads * 5 iteration counts (0,1,127,20000,100000) =15
workload profiles per runner. For each profile, verify five
boundary/random input triples and exact full 24-byte output across
all six compilers, then 5 warmup + 26 measured subprocess native
process executions per tool, seeded randomized order, exact output
rechecked per run. 15*6*26=2340 timed native runs per runner,
plus 15*6*5=450 warmup runs, and 15*5*6=450 independent
premeasurement correctness checks. Per runner report exact source
and ELF SHA256, tool version, CPU, Linux kernel, raw timing ns
samples, median/P95/P99/MAD from existing stats utility, fastest
of all five external compilers, STC speed ratio and per-profile
5x check. Include real zero-iteration calibration as its OWN
category. No kernel-only timing inference from process times.
Two runners GCC/Clang compile initial Stage0 separately; OS CPU
models may differ, so do not infer causal CPU effects from their
different runners. Sanitized Stage0 S107 correctness runs
separately without expensive timing.
This is an EXPLORATORY new STC independent competitor ledger,
not the full frozen 2700-case historical C V117 ledger and not
the whole frozen V110/V117 5x acceptance gate. Any slowdown
is reported honestly, without changing competitor optimization
flags or tuning to known benchmark input. PRODUCTION NO-GO.
S110 PREPARED, exact CI and raw results pending.

S110 exact accepted source 48fc3778839f7c52d3530751b823cde8bf776bfd,
tree 42e2c8191b1804a4f5a6ea4c7faec6b2e0a371e8; GitHub CI run 48785974944
GCC/Clang normal and ASan/UBSan Stage0/native 2/2 SUCCESS.
Native STC program code is emitted by the fully native S107
four-stage pipe compiler with anonymous O_TMPFILE and pubtmp
AT_EMPTY_PATH; GCC/G++/Clang/Clang++/Rust are ONLY independent
benchmark rival compilers, never STC FIRIN code generation.
This is a SEPARATE EXPLORATORY STC independent scoreboard, NOT
the frozen V110/V117 historical C benchmark score.

Two physical runners: gcc-seeded CI on AMD EPYC 7763 64-Core
Linux kernel 7.0.0-1020-azure; clang-seeded CI on Intel Xeon
6975P-C kernel 7.0.0-1018-aws. Rival versions on both runners:
GCC 13.3.0, Clang/Clang++ 18.1.3, G++ 13.3.0, rustc 1.98.0.
Rivals all compiled with optimized -O3 -march=native (Rust
-C opt-level=3 -C target-cpu=native). 3 arithmetic STC sources:
branch, chain, dual; each n=0,1,127,20000,100000; five
independent compilers used as external baselines. For each
profile: five randomized warmups and 26 timed subprocess native
programs per one of SIX executables, randomized measurement order.
Per runner: 15 profiles, 2340 timed process executions, 450
warmups, 450 premeasurement exact mathematical oracle program
executions; across both: 4680 timed, 900 warmups, 900 boundary
execution checks; every result exact 24-byte output and wrapping
u64 semantics. Raw ns timings, median/P95/P99/MAD and
provenance/ELF SHA256 are in the two real CI job logs.
Timing scope is whole native process including launch/framed IO,
NOT pure arithmetic loop kernel.

AMD EPYC 7763 S110 exploratory results:
STC faster than fastest of five rivals 14/15, fivefold 0/15.
n=100000 median nanoseconds, STC vs fastest rival:
branch 859790.5 vs GCC 698069.5 (ratio 0.812, LOSS);
chain 639815.5 vs Clang 738008.5 (ratio 1.153, WIN);
dual 718197.5 vs GCC 733075 (ratio 1.021, WIN).
Best process/startup ratio dual n=0 2.065, NOT 5x.

Intel Xeon 6975P-C S110 exploratory results:
STC faster than fastest rival 12/15, fivefold 0/15.
n=100000 medians:
branch 741453 vs GCC 449514 (ratio 0.606, LOSS);
chain 496838 vs Clang 475219.5 (ratio 0.956, LOSS);
dual 553796 vs GCC 505414 (ratio 0.913, LOSS).
Best process/startup ratio chain n=127 2.122, NOT 5x.
Combined 26/30 faster-than-best, 0/30 fivefold. The n=0
calibration profiles are included but must NOT be counted as
actual arithmetic throughput wins. For n=100000 branch is
the weakest case on both machines; large-loop accumulator
residency, memory traffic and branch lowering are priority S111.
Do NOT credit any historical C V117 wins or alter frozen
292/2700 ledger. No fully frozen independent 5x acceptance
or production promotion. Main frozen, production NO-GO.

## S111 candidate: general backward-edge aware register home selection

S110 exploratory independent GCC/Clang/G++/Clang++/Rust native
process audit remains the external performance baseline:
AMD 100k branch ratio0.812, Intel ratio0.606 vs fastest rivals,
so S111 examines an actual STC emitter bottleneck, not another
filename-only optimization. New pure STC experimental source
emit_bootstrap_loop_pressure.stc forks accepted S107 STC emitter.
The old source is untouched, and the new emitter keeps every
opcode, ABI, and syscall contract.

Register-home ranking previously used raw counts of main function
IR local accesses opcode6..8; now it builds a 16384-u64
difference-array ldelta from VALIDATED backward unconditional
IR branches opcode16: increment [target], decrement [backedge+1]
when within range. A single prefix scan computes current loop
depth; any local access at positive depth scores +8 instead of
+1; score=ordinary count outside loops. This is O(IR) over
main IR, not a quadratic loop-over-loop scan. It does NOT
special-case benchmark identity, STC source variable names,
run count or actual input values. Uses existing selection for
at most 3 register homes, spill fallback and fuse logic.
No-loop IR should produce byte-identical output to accepted S107.
Extra static u64 slots: 16384 (128KiB) inside verified max array
budget. No production claim.

S111 tests fork previous exact S110 native STC bootstrap audit,
rebuild lexer/parser/emitter to fixed point with candidate emitter,
check 5 independent no-loop source ELFs byte-for-byte, and run
96 independent arithmetic oracle cases over branch/chain/dual
and 8 iteration counts with 4 boundary/random input triples.
Normal GCC and Clang CI additionally perform paired randomized
5 warmup+21 measured process timing pairs for 12 profiles,
timing all native process startup and framed I/O, NOT arithmetic
kernel only; sanitized Stage0 uses correctness suite without
timing. The exact raw results determine whether to promote
the candidate or leave S107 baseline unchanged. Historical C
V117 acceptance and independent S110 fivefold 0/30 score
remain unchanged. PREPARED, CI proof pending, production NO-GO.

S111 exact experimental source 8f236f006f5655760e6ea0f9ced02993b795a6b0, tree
3174a79f8111aa68d67718380c684877d905884e, CI 48787335733 GCC/Clang
ordinary and ASan/UBSan Stage0/native test 2/2 SUCCESS.
New pure STC source emit_bootstrap_loop_pressure.stc has
O(IR) backward-edge loop-depth difference array ldelta16384
u64 and +8 weighting of main function local accesses in
loop bodies during 3-home register selection. It is a
GENERAL experiment, not keyed to any benchmark name/value.
Lexer 5400 B SHA256 ae56875a6123a7e06d7085498f0b9ab119cabc4a5e4c3baef556d579ac11108b;
parser 28680 B SHA256 37152e81de47bc28f1032803e99c51207bcd1b2ea7c762ee17c85372db0206bd;
candidate emitter 56440 B SHA256 b80b2af0917687a351670330b6ad22e675cbe27178b19b61415d5bcf898099e8.
Exact fixed point rebuilt 2 further generations, 5/5
no-backedge ELFs byte-identical, 96/96 independent
branch/chain/dual arithmetic exact u64 wrapping cases.
General six-local cold/hot loop successfully changed ELF
SHA256 7d18ea33fedc9e2345eb9a7a00fba179c02c1adac084eb1c6aec5dc3b067e31f
-> 85193cfc2afdcac8aef45e45cbfd91595603912e18ac769eafa05f310692474b,
with independent expected outputs matching across four run lengths.

CRITICAL PERFORMANCE RESULT: all three S110 fixed arithmetic
branch/chain/dual program ELF outputs were EXACT byte-for-byte
unchanged by S111 in both CI jobs (3/3), so no real-codegen
hotspot improvement occurred in the independent competitor
workloads. GCC seeded job ran on Intel Xeon 6975P-C; Clang
seeded job ran on AMD EPYC 9V45; runner CC and CPU not
attributable causally to one another.
12 paired native process profiles per job (branch,chain,dual x
0,127,20000,100000), 5 warmup pairs and 21 randomized
measured pairs per profile: 504 native timing samples per
runner, 1008 across both, with exact mathematical output.
At n100000, paired median ns baseline vs candidate:
Intel GCC branch 742256/732700 (1.01304x),
chain 489328/497683 (0.98321x),
dual 531248/529578 (1.00315x);
AMD Clang branch 566389/563264 (1.00555x),
chain 339709/339629 (1.00024x),
dual 389093/384566 (1.01177x).
These are NOISE when generated ELF is identical; not real
speedups. S111 experiment RETAINED but **NOT PROMOTED**.
Accepted S107/S108/S109/S110 baseline and main remain
unchanged. Five external-competitor frozen 5x acceptance
remains 0/30 on S110 exploratory ledger and production NO-GO.
Failed S111 runs 48787055912 (test directory reused) and
48787185503 (lexical rejection incorrectly passed to parser)
are not acceptance records. Both corrected in test harness.
No native STC language opcode modifications in this slice.

## S112 candidate — direct memory INC/DEC for spilled STC locals

After S111 acceptance (correctness PASS, no hot-workload codegen
change and not promoted), S112 forks accepted S107 emitter, NOT the
S111 register-pressure experiment. New experimental pure STC
emit_bootstrap_spill_step.stc detects the general main-function
IR pattern at stack-empty boundary:
getlocal v [opcode6], const 1 [opcode1], add/sub [opcode2 or3],
setlocal v [opcode8], with validated same v, and home[v]==0.
Existing four-op fuse first recognizes the same pattern; now it
emits a single 8-byte padded x86-64 instruction:
INC QWORD PTR [rbp+disp32] encoded 48 FF 85 disp32 90 or
DEC QWORD PTR [rbp+disp32] encoded 48 FF 8D disp32 90.
Both wrap modulo2^64 identically to original arithmetic.
The four original IR instructions remain validated by parser,
are never separately emitted, and the exact 24-byte size delta
is applied to all subsequent branch/ELF offsets. General
variable names/loop bounds/source identity are not considered
in the transform. Programs with no step pattern should remain
byte identical. Register-resident variables continue using
accepted S107 fusion rather than forced memory operations.
Branch flag carry differences irrelevant only because IR branch
compares set flags explicitly; independent output and branch
forward/backward regression must verify actual correctness.

Self-host new parser/lexer and S112 pure STC emitter with exact
native fixed-point rebuilding; run arithmetic 64-bit independent
oracle on S110 branch/chain/dual with 5 n values and 4 boundary/
random triples, and targeted spilled induction INC/DEC/underflow
64-bit tests with independent outcomes and ELF size checks.
GCC/Clang normal Stage0 performs randomized paired native
process wall-clock runs for 12 profiles: S107 baseline vs
candidate S112, 5 warmups +26 measured pairs, full process
startup+I/O; sanitized ASan/UBSan Stage0 performs same native
correctness without perf measurements. Require *actual ELF
difference* to claim any optimizer effect and exact equality
with baseline for non-affected programs. Even if beneficial,
independent fixed external GCC/G++/Clang/Clang++/Rust 5x
acceptance must remain separate. Main unchanged, no release.
PREPARED, exact CI pending.

S112 EXACT EXPERIMENTAL CI ACCEPTANCE source 94945cd471687611060aa9506468fd123d1df99a,
tree 4ba913b859ce37679970a9c87daeee64526fd58c, run 48788383895 GCC/Clang
normal and ASan/UBSan native oracle 2/2 SUCCESS. New
pure STC emitter opcode/ABI is unchanged, but its IR
fuser recognizes general spilled same-local opcode6,imm1,
add/sub opcode2/3,setlocal opcode8 at stack-empty IR
boundary. It substitutes one x86-64 8B padded
INC/DEC [RBP+disp32] machine instruction for existing
24B fused emission, saving EXACTLY 16 executable bytes per
pattern and correcting subsequent branch offsets.
No-loop/unused patterns retain 5/5 byte-identical ELF.
Each config: 114/114 independent new arithmetic exact
u64 tests (targeted INC, DEC, underflow, S110 branch,
chain, dual), and exact STC compiler fixed-point rebuild.
Total four configs: 456 arithmetic test instances, 20 old
exact ELF matches, 24 native rebuild instances. Genuine
different ELF on ALL three S110 arithmetic programs and
on separate direct step microcases. Program hashes accepted:
branch old 82fa9561cc0097a0933370829a9ab898b3d2c6dab1d1269c89d9fc4849c4686f
new 2ba9a67a695bc94fde24f20b2230beb778ef399f46f6b6e231523080440e54ae
chain old 3cc04da8caeeb1673af650988df6490ec98c3751708874c5bca39d272c12e080
new 0e72d02339ea1df46c92a696606f6600e41938d8a54c1d1f3821bbdab744d5fd
dual old b836c7e73b4c3c145f3cdd674dc6bdbf67bf9497c33884c3ca3c40bf0d172b8c
new 551fe091fd3186300d037d813237724fec1f1eae0742337316d6d7f230076742.
Candidate compiler lexer5384B sha0bfbe2d8a8112805e4927f4a60fde4ca2bf5892533626e96dfed4c9f2e28286c
parser28312B shae537197869541463850fa7c0d2ea0f4a1105d2ac55da0e2a18811256c4f58587
emitter56784B sha32a6d7761808a6898984fb3f29ab66753975f7b901db1cb5432303b8555f2c01.

Paired randomized 5 warmup and 26 measured FULL NATIVE
PROCESS+FRAMED IO pairs per 12 profiles per compiler seed,
624 timed executions per runner, 1248 total. GCC seed on
AMD EPYC 9V45 96-Core, candidate vs S107 old medians:
branch 100k 571375ns ->520895ns =1.09691x (9.69% speed ratio),
branch20k 225270->207103=1.08772x;
chain100k 347417->347767.5=0.99899x;
dual100k 389609.5->385333.5=1.0111x.
Clang seed on Intel Xeon Platinum8573C:
branch100k 931949.5->927355=1.00495x;
chain100k 632630.5->560081.5=1.12953x;
dual20k 284903.5->307377=0.92689x (regression);
dual100k 664870.5->680862=0.97651x (regression).
Across all 24 medians candidate faster 13, slower11.
Old and candidate generated ELF differ, unlike S111;
performance is still machine/profile dependent.
No independent GCC/G++/Clang/Clang++/Rust frozen 5x credit.
S112 accepted as an **EXPERIMENT** with verified correctness;
NOT PROMOTED to default due mixed performance regressions.
Initial failed run 48788261743 was test-only baseline
size expectation (existing S107 fused 24B rather than
unfused32B), corrected. Main and S107 remain unchanged.
Production NO-GO.

## S113 candidate: same-runner S112 vs S107 vs five real optimizing compiler rivals

S112 pure STC spilled-variable INC/DEC emulator has accepted GCC/
Clang correctness, byte-different S110 code, 16-byte shrink per
single-instruction transformation, but mixed process-speed results
and is NOT promoted as the default. S113 fork accepted S110
five-independent-rival oracle, altering ONLY test/provenance to
build a genuine candidate native STC S112 worker plus exact
accepted S107 STC native worker on the SAME runner.

S113 uses S107 bootstrap to build pure STC S112 emitter, then
2 full native self-rebuilds to exact fixed point. It produces
a native emitter process executable from S112-generated ELF
for the unmodified STC E104 pipe emission source. The S107
seven-argument anonymous O_TMPFILE/pipe/linkat STC native
driver invokes either the original S107 emitter or S112 worker,
plus the same S104 parser/lexer and framer. Both compile
identical branch/chain/dual STC source to exact independent
ELF bytes expected from their respective native selfhosts.
Both program outcomes must match independent precise u64 oracle.

Five independent external rivals remain unchanged:
GCC C -O3 -march=native, Clang C -O3 -march=native,
G++ C++ -O3 -march=native, Clang++ C++ -O3 -march=native,
Rust opt-level3 target-cpu=native. Seven generated executables
per profile on same runner: STC S112, STC S107 and 5 rivals.
Three workloads times n=0,1,127,20000,100000 =15 profiles,
5 warmup +26 measured random-interleaved native subprocess
executions per compiled executable and source/input; exactly
15*7*26=2730 timed processes, 525 warmups and 525 boundary
exact checks per GCC or Clang runner; 5460 timed, 1050 warmups
and 1050 boundary exact runs across two runners. Full process
launch+framed IO, NOT a microkernel-only claim. All seven tools
must return exact 24B math output every time. Reports medians,
P95/P99/MAD, raw ns, same-runner S107/S112 ratio, and fastest
of five external rivals per profile with 5x threshold explicit.
All exact output provenance and optimized rival versions are
pinned in CI logs. ASan/UBSan Stage0 performs native integrity,
S112 selfhost and smoke without expensive rival benchmarks.
This remains exploratory and never counts historical V110/V117
fixed 2700-case C benchmark wins toward STC 5x acceptance.
Production NO-GO and main untouched. PREPARED until exact CI.

S113 exact accepted experimental STC source 39481fcd2e0d4c34e51d64ffd8180d9abb05c1a0,
tree 65d106ff5264c69e792deac009be4a8e238b0f1e, CI 48789114870 GCC/Clang
native and ASan/UBSan bootstrap 2/2 SUCCESS. Important test
correction: the first S113 run 48788855896 failed exact output
because the emitter PROCESS was compiled using S112 but its STC
SOURCE remained S104's older emitter algorithm; compiling an
older compiler with a newer compiler does not replace that older
compiler's codegen. Fixed by new pure STC wrapper source
emit_bootstrap_spill_step_pipe_reap.stc, containing ACTUAL S112
fused INC/DEC algorithm plus pipein, error-path EOF drain and
pipewait. A child-active flag is a dedicated 1-word STC array,
preserving 31-local limit. The existing S107 STC driver,
parser/lexer/framer remain shared and exact.

Native S112 source self-hosts through 2 generations, compiles its
actual emitter worker executable, independently compiles a smoke
STC program in real nested kernel pipe with anonymous tmpout,
sealexe, pubtmp linked inode, and exact ELF SHA256 smoke PASS.
No runtime host C/Python/Bash in the native compiler; host
harness invokes optimized rival compilers for comparison ONLY.
S107 baseline and S112 candidate each compile exact same three
STC arithmetic sources with byte-for-byte matching independent
ELF oracles, and both binaries pass full mathematical oracle.
Five C/C++/Rust compilers compiled identically optimized flags
to S110. Seven native executables per profile: S112, S107, GCC,
Clang, G++, Clang++, rustc. 15 profiles per job:
3 kinds (branch/chain/dual) times n=0,1,127,20000,100000;
5 randomized warmups and 26 measured subprocesses PER tool
per profile. Each runner 2730 timed, 525 warmups, 525 exact
boundary executions; combined 5460 timed,1050 warmups,1050
independent boundary oracle. All 24B outputs match expected
wrapping u64 and raw provenance is in both CI job logs.

Same-runner CPU hardware differs:
GCC seeded job Intel Xeon 6973P-C; Clang seeded Intel Xeon
6975P-C. Cannot interpret compiler-seed effect independently
from CPU. On EACH runner S112 faster than fastest independent
external compiler in 12/15 profiles, combined24/30, fivefold
0/30. Historical V110/V117 5x frozen acceptance still open
and unchanged.
At n=100000 medians (ns): on 6973P-C GCC runner
branch S107706996 / S112685307.5 / fastest GCC407308.5,
new external ratio0.594344, S112 vs S107 1.03165;
chain old465463/new467176.5/fastest Clang428207,
external ratio0.916585, S112 vs S1070.99633;
dual old613739.5/new603798.5/fastest Clang534550,
external ratio0.885312, S112 vs S1071.01646.
On 6975P-C Clang runner:
branch old742075.5/new721383/fastest G++440412,
external ratio0.610511, S112 vs S1071.02868;
chain old493098.5/new485314.5/fastest G++473227,
external ratio0.975093, S112 vs S1071.01604;
dual old545837/new552471.5/fastest GCC502078.5,
external ratio0.908786, S112 vs S1070.98799.
S112 same-runner wins 7/15 per runner (14/30 total),
regresses 8/15 per runner. Neither S112 nor STC accepted
as 5x faster at real 100k arithmetic loop throughput.
S113 is ACCEPTED as independent AUDIT only, with no
promotion of S112 to default and no production deployment.
main unchanged, production NO-GO.

## S114 candidate — S88 register-to-register arithmetic merged into native S112

Independently verify historical S88 pure STC emitter source/test,
which already demonstrated direct 8-byte-padded ADD/SUB/IMUL/XOR
x86_64 operations between three existing register homes, alias
safe. S107 emitter lost the S88 home-to-home optimization while
subsequent IO/pipe/file safety was added. S114 forks S112 pure STC
spilled INC/DEC candidate (verified safe and code-size-reducing but
not promoted for general performance). New experimental source
emit_bootstrap_spill_home.stc combines both generally applicable
transforms, preserving all S107/S112 existing opcodes and source
regression behavior.

When the IR pattern getlocal dst, getlocal src,
operator ADD/SUB/MUL/XOR, setlocal dst is one stack-empty
validated four-instruction main block and BOTH variables
already have register homes among R8/R9/R10, emit exactly
one padded 8-byte native ADD/SUB/IMUL/XOR register instruction.
This does not alter register allocation, runtime inputs, STC
variable names or targets. Source and dest may be identical.
Previous generic home self-update was 24 bytes, therefore exact
saved 16 executable bytes. For other cases, original direct
constant fusion, S112 spilled INC/DEC, and S107 fallback are
unchanged. Codegen formulas are ported from S88 proven native
STC emitter/test, no new arbitrary machine instruction encoding.
No added IR variable locals or process syscall semantics.

New dedicated S114 test recreates source with accepted S107 native
STC compiler, exact fixed point for combined emitter, builds
accepted S112 as a same-runner baseline, and enumerates all
4 opcodes x3 dest homes x3 source homes=36 patterns with
independently enumerated exact x86-64 opcode byte templates,
180 mathematical wrapping-u64 boundary/random oracle tests,
and exact 16B reduction per case versus S112. Additionally
inherits all S112 spilled INC/DEC targeted and three full
arithmetic workload independent oracle tests, old no-match ELF
parity, and randomized same-runner S107-vs-S114 native timing:
12 workload profiles, 5 warmups+26 measured pairs, raw ns,
median/P95 and SHA256. GCC/Clang Stage0 ordinary timing and
ASan/UBSan native correctness CI. Performance terfi ONLY on
supported improvement and no harmful regression; never credit
historical C V117 benchmark toward pure STC 5x threshold.
Production NO-GO, main unchanged. PREPARED for CI.

S114 exact accepted experimental source 11bacfeb0e5a582572b255212ebc82595560a520,
tree ee7bfafdf751a569146d1ca07085686ec379b6fe, CI 48789907091 GCC/Clang
ordinary+ASan/UBSan Stage0/native 2/2 SUCCESS. New pure
STC emitter combines S112 direct spilled INC/DEC with the old
independently accepted S88 in-register ADD/SUB/IMUL/XOR from
3 register homes, preserving old syscall/IR/ABI functionality.
Candidate source emit_bootstrap_spill_home.stc selfhosted after
bootstrap transition and exact fixed-point rebuilt, no C/Python
runtime. In four configs, each verifies all 36 different register
home+opcode combinations against independent exact x86-64
instruction bytes and 5 wrapping u64 boundary/random outputs:
144/144 opcode checks, 720/720 alias arithmetic checks.
Each also reruns S112 114 exact arithmetic cases over inc/dec,
underflow, S110 branch/chain/dual (aggregate456/456), 5 old
unaffected exact ELF parity checks (aggregate20), and 6 native
component rebuilds (aggregate24). Genuine codegen differences
from S107 on all three S110 sources, exact executable bytes
saved branch48, chain32, dual32; fully matching math outputs.

Paired native process wall clock on two DIFFERENT CPU runners,
5 warmups+26 measured pairs x12 profiles PER runner,
624 timed native subprocesses per runner /1248 total.
GCC-seeded AMD EPYC 7763 64-core at n100000:
branch S107 820578.5 ns -> S114 746270.5 (1.099572x);
chain 633038 ->553484 (1.143733x);
dual 718477.5->631951 (1.136920x).
Clang-seeded Intel Xeon Platinum 8573C at n100000:
branch S107 920121.5->S114 736524 (1.249276x);
chain 649675.5->529927 (1.225972x);
dual 656740.5->541414.5 (1.213009x).
Each of 6 core long-running profiles improves. Combined
all profile medians 17/24 improve, 7/24 slower (mostly
process startup/short iterations); no blind all-profile
promotion. Changed ELF hash for branch
ef9fd3a5cac30d592894ff09bc2c15f7024053a2ba2b66e33f5d8c9623887263,
chain 273e4aa5c6bbef537ddaac063123ac5a2c538845f7d03ba646ed88a1563e36cf,
dual 938b4d7f80ca998cbb24317e19181ca1db23dba4531464dc87d05afc8a8afe2a.
S114 CI initial failed run 48789796308 was a test-only
assumption of one-step S112 parent bootstrap; actual first
generation differs, corrected in accepted two-transition
source. No external GCC/Clang/G++/Clang++/Rust frozen
5x acceptance. Experimental, no production/main promotion.

## S115 candidate — same-runner 8-executable external rival ledger for S114

S114 GCC/Clang 2/2 native exact acceptance established
36 home-to-home arithmetic opcode variants, 180 independent
u64 alias checks/configuration, 114 further arithmetic
checks/configuration, exact self-host and sizable long-loop
hotspot wins relative to S107. S115 tests whether these
translate into fastest external compiler gains. Fully
self-hosted pure STC S114 source is wrapped in its OWN actual
STC pipein/pipewait/error-drain emitter executable using
emit_bootstrap_spill_home_pipe_reap.stc; not simply compiled
older emitter source. Test additionally builds same-machine
pure STC S112 worker from its exact accepted source and
preserves accepted S107 worker. All three STC emitter workers
are invoked with SAME anonymous inode S107 tmpout->four-stage
pipe->sealexe->pubtmp native STC driver, lexer, parser,
framer. Each produced branch/chain/dual ELF checked exactly
against its independently compiled respective native STC
emitter output, byte hashes and 0700 executable mode.

Five external compiler rivals unchanged (GCC/Clang C -O3
-march=native, G++/Clang++ C++ -O3 -march=native,
rustc -C opt-level=3 target-cpu=native). EIGHT actual
executables per profile: native S114,S112,S107, plus
5 external. 3 true arithmetic sources x5 counts n=0,1,
127,20000,100000 =>15 independent profiles per CPU runner.
Each gets 5 warmup and 26 measured randomized interleaved
native executions per executable, whole process incl startup
and framed IO, not pure arithmetic kernel. Per runner:
15*8*26=3120 timed,15*8*5=600 warmups,
15*5*8=600 independent oracle cases. Both runners:
6240 timed,1200 warmups,1200 exact boundary test runs.
Report raw ns medians P95/P99/MAD of all 8 and both
S107/S114 and S112/S114 ratios; fastest external competitor
and its actual 5x threshold, including slowdowns with no
promotion. Separate zero-iteration calibration from actual
throughput. ASan/UBSan Stage0 exercises S114 fixed-point
and native full pipe smoke test, not timed external rivals.
These are exploratory S115 STC-only metrics, NOT historical
frozen V110/V117 native-C 2700-case acceptance. Full
production NO-GO and main unchanged. PREPARED for exact CI.

S115 EXACT independent competitor acceptance source 89345bafe6e7a80b472d7c47e5285fa26e0e082e,
tree 7659ab8db70be8e3fa66bb37c73d587a3d780275, CI 48790297412
GCC and Clang independent runners normal and ASan/UBSan native
Stage0 2/2 SUCCESS. S114 genuine pure-STC source executed as
a S104-style error-draining pipe-native emitter worker, not a
different compiler compiling stale source. The S114 self-hosted
native emitter, S112 self-hosted native emitter and accepted
S107 native emitter independently produce exact same-source
arithmetic codegen and byte-exact check against their respective
independent native STC compiler outputs. Seven? Actually EIGHT
native executables run per profile: S114, S112, S107, optimized
C GCC, C Clang, C++ G++, C++ Clang++, optimized Rust.
All require exact output matching independent u64 arithmetic oracle.
The S107 native O_TMPFILE -> full framer/lexer/parser/emitter
anonymous pipe -> fsync/fchmod sealexe -> linkat pubtmp driver
retains prior native no-filename publishing safety properties.
S114 emitter selfhosts through native exact fixed point and
compiled genuine STC native pipe smoke PASS.

Each of two runner jobs: 3 kinds (branch/chain/dual) times
n=0,1,127,20000,100000, 15 profiles, 8 executables,
5 warmups+26 measured process+framed IO wall-clock executions
per profile per executable, exact 24B output every run.
3120 timed,600 warmups,600 independent boundary oracle executions
per runner; combined 6240 timed,1200 warmups,1200 boundary
checks. Both jobs ran on Intel Xeon 6975P-C (distinct hosted
runners); independent raw ns in CI job logs. Five external rival
compilers use unmodified GCC/Clang/G++/Clang++/rustc optimized
-O3/-march=native and Rust opt-level3 target-cpu=native.
This is separate exploratory STC S115 ledger, NOT frozen historical
V110/V117 2700-case native C acceptance.

Clang-seeded Intel 6975P-C at n100000 medians ns:
branch S114 466165, S112 591480, S107 598496,
fastest external G++ 450660, external ratio0.966739 LOSS;
chain S114 430197.5, S112 495289, S107 501379,
fastest G++ 480156.5, external ratio1.116130 WIN;
dual S114 489036, S112 547688.5, S107 544851,
fastest G++ 500949, external ratio1.024360 WIN.

GCC-seeded Intel 6975P-C at n100000 medians ns:
branch S114 462310.5, S112 588048, S107 606288.5,
fastest G++ 441837, external ratio0.955715 LOSS;
chain S114 429241, S112 487984.5, S107 491605.5,
fastest Clang 467343, external ratio1.088766 WIN;
dual S114 492409.5, S112 534763, S107 550819,
fastest G++ 503956, external ratio1.023449 WIN.
S114 now beats ALL FIVE independent optimizing rivals in both
long-chain and long-dual profiles n100000 on two same-CPU hosted
runner conditions; branch n100000 remains slower than best.
Combined exploratory external fastest-rival wins 14/15 per runner,
28/30, fivefold wins **0/30**. n=0/1 startup calibration
must not be presented as 100k arithmetic-loop throughput victory.
No performance claim for AMD from this S115 Intel-only pair,
and no frozen C historical V110/V117 5x transfer to STC.
Both S107 and S112 are real same-runner native STC controls.
S115 ACCEPTED as independent exploratory benchmark/audit.
S114 emitter remains experimental, no main/default promotion or
production release. PRODUCTION NO-GO. No duplicate CI.

## S116 EXPERIMENT — guarded cmp+short Jcc fusion for near forward branches

S115 independent eight-executable external audit (S114,S112,S107,
GCC,Clang,G++,Clang++,Rust) is ACCEPTED on exact source
89345bafe6e7a80b472d7c47e5285fa26e0e082e,
CI 48790297412 GCC/Clang 2/2 SUCCESS, 6240 timed executions
+1200 boundary oracle cases, fastest external rival beaten 28/30
exploratory profiles, 5x wins 0/30. Underlying main and accepted
baseline unchanged. Specifically n=100000 branch remained slower:
Intel Xeon 6975P-C GCC-seeded S114 462310.5 ns versus fastest G++
441837 ns, ratio .955715; Clang-seeded S114 466165 ns vs G++
450660 ns, ratio .966739. These are actual same-runner medians.

S116 introduces pure STC experimental
emit_bootstrap_branch_near.stc forked S114 source, retaining
all S107 safety and S112/S114 arithmetic transforms. It attempts
a conservative and general branch-specific codegen reduction,
no benchmark names/hardcoded inputs. Existing main-function
IR fusion: main boundary, getlocal lhs, getlocal rhs,
one validated comparison (<,==,!=), forward conditional
branch, with fuse states 17/23/11/12, both operand homes in the
three R8/R9/R10 register homes; target forward and original
unoptimized static offset displacement positive below 96B.
Then replace separate 8B padded register CMP and 8B padded
0F 8x rel32 Jcc with ONE 8B padded sequence:
4D 39 C0+regreg, short Jcc opcode 73/75/74, rel8, 3 NOPs.
Saves exact 8 code bytes per eligible branch and removes a
32-bit displacement/long conditional jump when safe. Extra
fuse29 suppresses original Jcc emission and increases ELF
offset reduction by 8; all branch target offsets are recalculated
in the existing single pass. Far, backward, nonreg comparisons
retain old 32-bit path. The bound is conservative by design,
because shortening intervening instructions in forward span
can only move its target closer, not farther. Unconditional
backward loop edges are unchanged; no unproven range relaxation.
S116 uses existing locals, opcodes and STC->ELF abi; no new C
compiler or runtime dependence after existing Stage0 seed.

Dedicated test_stc_branch_near.py reuses S114 exact full native
selfhost, 36 direct-register opcode plus 180 alias-oracle tests,
spilled INC/DEC, independent arithmetic 64-bit boundary/random
oracle and 12-profile randomized paired full native process
timings. Additionally builds accepted pure S114 as a same-runner
control from exact source and checks 3 conditional operators
(<,==,!=), 37 exact runtime input triples per operator including
u64 boundary and deterministic pseudorandom, independent
unsigned oracle; exact cmp/Jcc short opcode templates; 8B
program-size reduction and far-forward exact ELF parity.
The benchmark baseline for S116 is S114 (not older S107) to
prevent crediting historical work. GCC and Clang native plus
ASan/UBSan Stage0 jobs. No external 5x or production claims.
S116 PREPARED, exact CI pending. Do not promote before proof.

S116 exact acceptance (EXPERIMENT, not default) source 581eb5d635efd66d8335edab5109e40651f5dc93,
tree 8cd887a4c828fa9dcf61f208065d21b9aed95bcf, CI 48791811462 GCC/Clang
normal + ASan/UBSan seed 2/2 SUCCESS. S116 compiler
emit_bootstrap_branch_near.stc is pure SÜTLAÇ and keeps all
S107 S112 S114 accepted behavior. Selects only validated
forward comparison branch with 2 register homes, original
unoptimized offset distance <96B. Fuses native x86-64
CMP reg,reg + short Jcc opcode 0x73/0x75/0x74 into
a single 8B padded block, removing separate long Jcc.
The relocated IR opcode15 was originally 16B; new fuse29
MUST reduce by 16B (not 8) in offset table, while actual
emitted ELF is 8B smaller than the previous fused S114
CMP+long Jcc pair (16B->8B). Confirmed exact ELF size
and executable header; separate backward and far-forward
branches retain original form. Source no special-case
benchmark variable names or runtime numeric values.
Tested short Jcc three condition variants < == !=, each
with 37 boundary/random input triples, 111 independent
math cases per config and 8B exact ELF size reduction,
byte-level x86 opcode/padding check; long-forward fallback
byte-identical to S114. Four native test configs combined
444/444 near-branch oracle instances, 144/144 direct
home opcode cases, 720/720 independent alias arith cases,
456/456 other u64 cases, 20/20 unaffected exact ELF,
24/24 native selfhost rebuilds. S114 same-runner control
fixed-point selfhosted independently; GCC and Clang
ASan/UBSan Stage0 also passed.

GCC-seeded CI CPU Intel Xeon 6975P-C, randomized paired
full native process+framed I/O medians:
at 100000 branch S114 568753 ns, S116 545015.5 ns,
1.04355x (+4.36% performance ratio);
at 20000 branch S114 235724 -> S116 233067 ns, 1.0114x.
Clang-seeded CI CPU same Intel Xeon 6975P-C:
at 100000 branch S114 566239 ns -> S116 535310.5 ns,
1.05778x (+5.78% performance ratio);
at 20000 branch S114 234177 -> 229742 ns,1.01930x.
Other chain/dual source ELF byte-identical between
S114 and S116, so their subpercent process timing differences
MUST NOT be claimed as new codegen speedups.
Workload ELF branch old S114
ef9fd3a5cac30d592894ff09bc2c15f7024053a2ba2b66e33f5d8c9623887263
new S116 e9b80405ce8af43a398146344e62daf8a3855ec94fa55d45e7f621d688dab306,
code size -8B; chain and dual SHA unchanged.
Both runners 12 profiles, 5 warmup +26 measured
randomized process pairs: 624 timed per runner,
1248 combined; no standalone kernel-only claim.

Failed runs 48791587387 (Python local variable mistakenly
shadowed source() helper) and 48791678586 (IR Jcc original
size 16B incorrectly treated as 8B for new fuse29)
are NOT acceptance; both fixed at accepted CI.
External five optimized GCC/Clang/G++/Clang++/Rust
independent S116 comparisons NOT yet accepted here;
historical fixed V110/V117 5x credit remains zero.
S116 EXPERIMENT ACCEPTED for local correctness and
same-runner branch speedup. Production NO-GO.
Main not changed and no duplicate run.

## S117 — nine independently executed native binaries on same CI runner

S116 local native GCC/Clang + ASan/UBSan pure STC accepted on
source 581eb5d635efd66d8335edab5109e40651f5dc93,
run 48791811462 2/2 SUCCESS, exact new <=96B forward
CMP+Jcc short correctness; independent no-operator-change
chain and dual ELF byte parity; branch S114->S116 8B less
and 100000-iteration full process speedup 1.04355x and
1.05778x on Intel Xeon 6975P-C across two seeded jobs.
This is NOT external 5x acceptance.

S117 extends S115's exact native competitor audit. Real
S116 pure STC short-near-branch emitter is built by S107
and exact native STC selfhost fixed point, with a genuine
pipein/pipewait/error-drain source wrapper based on the
actual S116 emitter codegen (no stale earlier-emitter bug).
S114 and S112 native pure STC emitter workers are likewise
built from their own independent accepted STC sources;
S107 remains the original accepted main/pipe worker.
Identical source for branch,chain,dual is compiled by all
four native STC emitters using the existing S107 native
framer/lexer/parser/anonymous O_TMPFILE driver; emitted ELF
is independently verified by the correct respective compiler
and 0700 permissions. Except branch, S116 vs S114 ELFs must
be byte-identical for chain/dual; branch must be different.
External rivals GCC, Clang, G++, Clang++ and rustc use same
S115 exact source, native optimization flags and independent
math oracle. NINE distinct native executable paths per profile:
S116, S114, S112, S107, external five.

Two GCC/Clang-seeded Ubuntu x86_64 CI jobs each 3 kinds x
five n values (0,1,127,20000,100000)=15 profiles.
Each profile runs 9 binaries in randomized interleaved order
for five warmups and 26 timed raw ns samples, full native
subprocess launch and framed input/output, not kernel-only.
Expected per runner 3510 measured, 675 warmups, 675 exact
boundary compiler executions; combined 7020 timed,1350
warmups,1350 boundary u64 oracle checks. External competitor
winner is fastest of FIVE external compilers only (not
STC S114), and report same-runner S114 vs S116 ratio and
fastest-rival ratio with raw samples. 5x unearned unless
S116 <= fastest external ns/5 on EVERY required frozen
profile, which is NOT assumed. No promotion or main update.
CI PREPARED; report only after actual terminal logs.

S117 EXACT external rival audit ACCEPTED on source 51f63b09ac51d7a7141b34d8de750ce5b3e5602d,
tree 6f425bc51f222104afe4dfac65619b9704193adb, CI 48792236133,
GCC/Clang hosted normal + ASan/UBSan Stage0 2/2 SUCCESS.
S116 uses real pure STC emitter code compiled into a separate
pipe-reaping worker source
emit_bootstrap_branch_near_pipe_reap.stc, verifies exact output
against S116 native selfhost; S114, S112, S107 likewise have
their OWN native STC compiled emitter source and identical
shared native O_TMPFILE driver/lexer/parser/framer. Genuine
native STC compiler, not old native C code or stale codegen.
Nine actual native executable paths per workload:
S116,S114,S112,S107,GCC C -O3,Clang C -O3,
G++ C++ -O3,Clang++ C++ -O3,rustc opt-level3.
Three exact STC arithmetic sources branch,chain,dual; five
n=0,1,127,20000,100000. Per runner 15*9*26=3510
randomized timed process executions; 675 warmups,675
independent math boundary exact executions; across both
runner jobs 7020 timed,1350 warmups and1350 boundary
oracles. All 24B output exact, all ELF provenance hashes
and raw ns saved to CI logs. Full native process+framed I/O
timing, not kernel-only. All S116 vs S114 chain/dual ELFs
byte-identical; branch ELF differs exactly from S114
due short Jcc. All three control emitters independently
compiled exact expected ELF bytes.

Different machines: GCC-seeded runner AMD EPYC 9V74 80-Core,
15/15 fastest-five external wins; Clang-seeded runner Intel
Xeon 6975P-C, 14/15 fastest-five external wins.
Overall 29/30 faster than fastest external rivals but
0/30 fivefold threshold. Do NOT compare runtimes across
AMD/Intel as if only different seed CC.

n=100000 AMD EPYC 9V74 per-tool medians ns:
branch S116 722912 vs S114738855.5 (1.02205x),
fastest G++757688.5 => external ratio1.048106 WIN;
chain S116 502850.5 vs byte-identical S114487883
(0.9702x apparent timing noise), fastest G++790306.5,
external ratio1.571653 WIN;
dual S116509531 vs byte-identical S114511588.5,
fastest Clang749561, external ratio1.471080 WIN.
n=100000 Intel Xeon6975P-C:
branch S116549216 vs S114566907 (1.03221x),
fastest G++433521.5 => external ratio0.789346 LOSS;
chain S116429754.5 vs byte-identical S114419728,
fastest Clang459262, external ratio1.068661 WIN;
dual S116484526 vs byte-identical S114479788.5,
fastest Clang486609.5, external ratio1.004300 WIN.
No causal compiler-only hardware claim possible; no
fivefold win and no guarantee on independent frozen
V110/V117 historical 2700-case 5x acceptance.
S117 is ACCEPTED as exploratory independent benchmark
with S116 variant RETAINED but NOT PROMOTED. Main and
production unchanged; production NO-GO. No duplicate CI.

## S118 candidate — native x86-64 short unconditional JMP for in-range targets

Accepted S117 pure STC external audit: CI 48792236133 2/2
SUCCESS, S116 vs 5 independent rival compilers on nine
executables, 7020 timed runs and 1350 independent boundary
executions; 29/30 wins over fastest external but 0/30 5x.
Independent runner hardware AMD EPYC9V74 & Intel Xeon6975P-C:
at n100000 branch external ratios 1.048 AMD and .789 Intel,
so production and frozen 5x remain NO-GO.

S118 forks accepted pure STC S116 emitter without changing
the x86_64 native runtime, main branch or accepted old source.
Optimizes IR opcode16 unconditional JMP only, with known
validated per-function target and FINAL emitted byte offsets.
For a forward target, require positive byte offset difference
<130 (since JMP rel8 is computed from its first 2 bytes;
forward rel8 must <=127). For a backward target, require
distance from target to opcode <127 (rel8 >=-128 after 2B).
When within range, emit EB rel8 and six following NOP bytes,
exactly 8 bytes total. Otherwise retain previous 3 NOP +
E9 rel32 in identical 8B word. No ELF file size/offset change,
no extra IR, no benchmark profile name/value special cases.
Emitted short jump target is computed from final offsets,
rather than pre-fusion early offsets; no unsafe unsigned
wrap used as range check. Conservatively fail closed to near
32-bit jump for distant or equal/self targets. Applies equally
to small loop backedges and near forward if/else bypass.
Existing S116 short conditional CMP+Jcc and S114 home/spill
arithmetic remain unchanged. This is experimental control-flow
encoding, not a 5x claim.

Dedicated test_stc_short_jump.py selfhosts S118 lexer/parser/
emitter through exact native rebuilding; independently
selfhosts S116 same-runner control. Tests small forward/backward
short targets with original/new ELF difference, unchanged ELF
length+header, EB rel8 6 NOP padded template, 8-byte constant
control-flow output, 64-bit mathematical oracle. Far forward
and backward sources must preserve byte-exact accepted S116
ELF code. Reuses 3 short conditional Jcc variants with 111
boundary/random oracle results per compiler, all direct
register ADD/SUB/IMUL/XOR aliases, memory INC/DEC, S110
branch/chain/dual arithmetic, long-source condition and
standalone native rebuild. Normal GCC/Clang jobs perform
randomized paired 5 warmups+26 measured runs across 12
profiles against accepted S116, FULL native process+I/O.
Sanitized Stage0 jobs perform correctness only. Separate
independent external five-compiler acceptance remains open.
CI PREPARED. Production NO-GO.

S118 EXACT native short JMP acceptance source
26f122c53a9448ad5ef79cacadd186fd07330f2b, tree
b1dbc0c2dd325a734657775e41ff45fe3b0ea35c,
run48794990731 GCC/Clang2/2 SUCCESS including ASan/UBSan.
New emit_bootstrap_short_jump.stc output opcode16 uses
real final target byte offset, safely emits EB rel8 followed
by 6 NOPs ONLY for near forward or backward (signed8 in
range). Otherwise preserves former 3NOP + E9 rel32 8B
instruction. Independent native short forward/backward 2
sources changed their emitted ELF with no length change;
2 long forward/backward programs exactly preserved S116
ELF; four native CI configs combined 56 exact near JMP
program output checks, 8 far exact parity matches, 444
short conditional Jcc exact u64 cases, 720 direct
register alias oracle, 456 independent arithmetic
oracle, 20 no-step old-ELF parity and 24 selfhost exact
native rebuilds. Existing zero-staging O_TMPFILE native
compiler preserved.

Same-runner paired 5 warmup+26 timed FULL native subprocess
and IO 12 profiles per runner, total1248 timed executions.
AMD EPYC9V74 GCC-seeded at n100000:
branch S116536452.5ns -> S118541319.5ns =0.991x,
chain385990->372320.5=1.0367x,
dual407026.5->382846=1.0632x.
Intel Xeon6975P-C Clang-seeded at n100000:
branch529720->525859.5=1.0073x,
chain422712.5->388639.5=1.0877x,
dual478758.5->449906=1.0641x.
Separate compiler-seeded runner CPU changes mean only
within runner paired ratios count. S118 genuinely changes
chain/dual code, both register and memory transformations
already accepted; ELF length unchanged. Primary Intel
branch bottleneck NOT solved, so S118 retained purely as
verified EXPERIMENT, no production/5x claim and no
default/main promotion.

## S119 candidate: ten actual native executables and independent rival audit
S119 prepares native S118 pipe wrapper with its OWN
pure STC emitter algorithm, child-active sentinel, EOF
drain, pipewait and no C/Python/shell runtime, using
shared S107 anon O_TMPFILE driver. Four genuine STC
controls S116,S114,S112,S107 each built from ITS OWN
source and compiled into native worker executable, with
exact generated ELF SHA256 check per same STC workload.
Five independent optimized external compilers unchanged:
GCC Clang G++ Clang++ Rust -O3/native.
Ten separate binary programs per workload; 15 profiles
3 kinds branch/chain/dual times n0,1,127,20k,100k.
Each runner 3900 timed,750 warmups,750 independent
boundary oracle exact executions; combined two runners
7800 timed,1500 warmups,1500 independent exact checks.
Randomized interleaved order and raw ns provenance.
Same-runner S116/S118 ratio determines whether S118
actually improves hot arithmetic, fastest of five
external determines direct wins and 5x threshold.
No frozen historical V110/V117 C 5x credit. S119
PREPARED until exact CI terminal completion;
production remains NO-GO, main untouched.

S119 exact native STC external rival acceptance
source e0fe6c2b0fae85de9c0568a3ca5d3a6e4b69e682, tree 577350640feeb2d059754449beb619863080142e,
CI 48795379268, GCC and Clang seeded x86_64 normal +
ASan/UBSan Stage0 jobs 2/2 SUCCESS. Accepted as
independent performance AUDIT, not production or default.
All 10 actual native executables generated and exact-validated:
pure STC S118 shortJmp, S116 shortJcc, S114 reg-home,
S112 spilled-step, S107 anon baseline, independent optimizing
GCC/Clang/G++/Clang++/rustc (C/C++ -O3 -march=native,
Rust -C opt-level3 target-cpu=native). Each native STC
emitter worker executes its OWN independently accepted
STC emitter source in the same S107 O_TMPFILE atomic
four-stage pipe chain, not a stale emitter compiled by
a newer code generator. Matching independent compiler
ELF hashes, executable mode, selfhost native exact
rebuild and pipe smoke verified; exact 24-byte
wrapping-u64 output and all boundary vectors verified.

15 profiles/job, 3 true arithmetic kinds (branch,chain,dual)
x n=0,1,127,20000,100000, ten programs each.
Each run 5 randomized warmup+26 randomized measured
native full process+framed IO samples per tool/profile.
Per runner 3900 timed,750 warmups,750 independent boundary
oracle checks; aggregate 7800 timed,1500 warmups,1500
boundary oracle successes. Both jobs ran Intel Xeon 6975P-C
reported CPUs (different hosted VMs), so no AMD S119
conclusion, and GCC/Clang seed results cannot be isolated
as toolchain causal differences.

GCC-seeded n100000 medians ns:
branch S118538247.5 vs S116544884.5 (1.01233x),
fastest G++433091.5 => external ratio0.80463 LOSS;
chain S118390774.5 vs S116424714.5 (1.08685x),
fastest Clang461434.5 => external ratio1.18082 WIN;
dual S118451802 vs S116479888 (1.06216x),
fastest G++491417 => external ratio1.08768 WIN.
Clang-seeded n100000:
branch S118 540411.5 vs S116 555978.5 (1.02881x),
fastest G++447956.5 => ext ratio0.82892 LOSS;
chain S118 410387.5 vs S116432976.5 (1.05504x),
fastest G++478113 => ext ratio1.16503 WIN;
dual S118 466243.5 vs S116486015.5 (1.04241x),
fastest G++500852 => ext ratio1.07423 WIN.
S118 wins fastest-of-5 in 14/15 per seeded runner,
28/30 combined; mandatory fivefold threshold 0/30.
S118 same-runner beats S116 in 11/15 GCC seeded and
8/15 Clang seeded, 19/30 overall; no universal dominance.
All hot-codegen outputs changed by S118 rel8 JMP, unlike
S111 unchanged ELF timing noise, but run-level jitter
still means independent median evidence is not proof
of performance on all platforms. Do not transfer
legacy frozen V110/V117 C-code 5x acceptance to STC.
S119 accepted exploratory only, not main, no release,
PRODUCTION NO-GO, no duplicate CI triggered.

## S120 candidate: syscall-safe fourth R11 register home in pure STC

S119 exact CI 48795379268 GCC/Clang 2/2 SUCCESS, 7800
native process timing samples and five independent rivals,
28/30 fastest-rival wins but 0/30 at the mandatory 5x
threshold; n100000 branch still slower on Intel. No promotion.

S120 experimental pure STC emitter
emit_bootstrap_guarded_r11.stc is forked from accepted S118.
Accepted runtime uses R12 mmap base; R13 data arena; R14/R15
input buffer state; RBX output buffer; R8-R10 three homes.
R11 is clobbered by Linux x86-64 syscalls, therefore the
fourth home is allowed only when statically proven safe.
A variable must have explicit first main-function let/set
definition, >=2 IR accesses, be otherwise unallocated, and
the entire interval from first through last IR use contains
ONLY pure opcodes1..8 and branch/compare12..16. Any
input64, write64, file/pipe/spawn, user function call, return
or other effectful opcode inside this lifetime rejects
fourth home. Conservative CFG checks reject branches
entering the live range from before its initialization,
from after its last use, or going backward out of its
initial-definition boundary. No benchmark names, numeric
input counts or program identity influence allocation.
STC functions are unaffected; only main can use R11.
Old three-register fallback is unchanged if proof fails.

S120 tests build native S120 through accepted S107 bootstrap
and exact fixed-point self-host, and build accepted S118
as a same-runner independent native control. A specially
written 4-input loop with early I/O then local counter
and late I/O must change exact ELF and match independent
u64 math oracle for 0,1,2,127,20k,100k iterations and four
boundary/random seed triples each. The same program with
write64, input64 or user function call INSIDE counter lifetime
must preserve accepted S118 ELF byte for byte, proving
fail-closed syscall clobber safety. Inherit all S118 exact
short JMP forward/backward, short conditional CMP+Jcc,
home-to-home arithmetic and spilled INC/DEC acceptance,
plus GCC/Clang normal and ASan/UBSan Stage0 native CI.
Paired benchmark compares S118 to S120 on identical runner
with process startup+I/O included, 12 profiles each and
5 randomized warmups +26 measured pairs per profile.
No historical V110/V117 5x credit. Production NO-GO.
S120 PREPARED for terminal exact CI; do not promote early.

S120 ACCEPTED EXPERIMENT (NO DEFAULT PROMOTION), source 45c501ec98d50c25e3d1a679e462e85b9c3fcfa7,
tree 553011b32cf3e246eebd96c8a0afd20fc57945ce, CI 48798667591,
GCC/Clang normal plus ASan/UBSan Stage0 2/2 SUCCESS.
Native emitter written in pure STC, exact fixed-point
self-host to lexer5384B SHA b3c9b502b03340589fe7dbaedab3f059f879b6f8691dcb250e65e398c0a42535,
parser28312B SHA 8447a480f30569de6e0e2981d0ba99cc3bad0c2f8196e4c937bd94b73b1918e7,
emitter63312B SHA 44d614afa7f42f978296b85164b7a703c9208513d2469f642c186898e2fe12ec.
Actual statically allocated 4th register home is Linux
syscall-clobbered R11; only live ranges without syscall,
user function call or effectful opcode are eligible.
The CFG interval closes over backward jump sources BEFORE
the syscall hazard scan, so loop induction may be selected
without ignoring writes/calls in the backedge path.
Build rejected fourth home byte-identically in three
specific hazardous programs: write64, input64 or user
function call within the candidate lifetime.
Separate 4-input STC loop safely assigns 4th home and
has 24 independent exact u64 oracle checks per
configuration, 96 across four configs. Hazard fallback
3 per config, 12/12 old STC S118 ELF parity instances.
All legacy S118 short JMP, short conditional JMP,
direct register alias arithmetic, spilled INC/DEC and
native 6 exact rebuilds per config retained; 114/114
arithmetic test cases per config, total456/456,
20 old no-step ELF parity, 24 rebuilds.
All three S110 arithmetic branch/chain/dual generated ELF
SHA-256 changed and exact size shrank 8B each.
Source SHA256s of new ELF on GCC seeded:
branch 222b7911a295ab55f9a97280c06acf4c18cacd95399332e8f83c070d0cab75be,
chain 5dd2b094f36dc9b8df5b94a28b7704cdd3ae62f7318bd7645883b7bd369a0615,
dual 839ae52d417ad42b9f7db690c5a6436080d199d2ff3e3e7507afc4cf044e7982.
Paired native full subprocess + input/output:
12 profiles per runner, 5 warmup +26 measured pairs,
624 timed native executions per runner,1248 total.
GCC-seeded Intel Xeon 6975P-C at n100000 (ns):
branch S118537293.5 -> S120523925.5 (1.025515x),
chain396179.5->375223.5 (1.055849x),
dual461014.5->437536.5 (1.053660x).
Clang-seeded AMD EPYC 7763 64-Core at n100000:
branch682019->675250 (1.010024x),
chain526700->514687 (1.023340x),
dual587924->582599 (1.009140x).
S120 faster on 10/12 Intel profiles and 8/12 AMD profiles,
18/24 across both; NOT universal, and runner CC seed
and CPU platform effects cannot be isolated. Independent
five optimized external rivals NOT yet tested for S120,
so frozen V110/V117 fivefold STC acceptance still OPEN,
0 established fivefold wins on previous S119. Production
NO-GO, accepted S118 and main unchanged.
Rejected S120 CI attempts 48798153803 parser unsupported
<= syntax, 48798338072 test declaration order, and
48798497355 overstrict loop lifetime before CFG closure,
none counted as acceptance. Exact only terminal
success 48798667591 is authoritative.

## S121 candidate — eleven same-runner native executable external audit

S120 pure STC fourth R11 home exact accepted at source
45c501ec98d50c25e3d1a679e462e85b9c3fcfa7, CI
48798667591 GCC/Clang normal+ASan/UBSan2/2 SUCCESS.
All valid STC programs remain exact, new lifetime pure-IR
loop with R11 differs, rejects unsafe input64/write64/function
call within candidate lifetime, 24 exact custom independent
u64 cases/configuration, 3 unsafe ELF parity/configuration,
all selfhost fixed point. S120 n100000 speed ratios vs
accepted S118 on paired same machine: Intel 6975P-C
branch1.025515,chain1.055849,dual1.053660; AMD EPYC7763
branch1.010024,chain1.023340,dual1.009140.
Historical fivefold target still open.

S121 forks S119 exact external opponent harness,
and uses the actual pure STC S120 emitter with its OWN
error-draining pipein/pipewait wrapper compiled into a
native executable, then emits exact STC arithmetic
branch/chain/dual ELFs through accepted S107 7-argv
anonymous O_TMPFILE native driver, not stale prior codegen.
S118 (previous baseline) is independently re-selfhosted
and built from its own pure STC source and native pipe worker;
so are S116,S114,S112, and S107 base. All generated binaries
must match corresponding native compiler's independent
SHA256 ELF; S120 vs S118 changes code and reduces each
of the three actual arithmetic programs exactly 8 bytes.
Five C/C++/Rust rivals optimized with same S119 flags
and exact independent 64-bit arithmetic oracle.

11 actual native executables per profile (S120,S118,S116,
S114,S112,S107,GCC,Clang,G++,Clang++,rustc).
3 real arithmetic sources times n0,1,127,20k,100k
=15 profiles per independent CPU runner. Randomized
interleaved 5 warmups +26 full native process+framed IO
timed executions per binary/profile, per runner
15*11*26=4290 timed and825 warmups,825 independent
boundary oracle executions. Across GCC/Clang seeded
runners 8580 timed,1650 warmups,1650 exact boundary
tests. Raw ns and SHA256 provenance, fastest independently
optimized EXTERNAL rival, same-runner S118/S120 ratio,
all other STC control timings, 5x threshold all reported
as outcome not assumed. ASan/UBSan Stage0 retests
native selfhosting and pipe smoke. No frozen historical
V110/V117 C-language code acceptance transfer.
No main or production promotion, PRODUCTION NO-GO.
S121 PREPARED until exact CI terminal and raw log audit.

S121 EXACT same-runner native S120 external-rival AUDIT
ACCEPTED source 7c26a62f2601f2f2d2011884f874a8c275061818, tree 1d20557754352bc2f53ec9fa8a32e63aa979f72c,
CI 48799152897: GCC/Clang normal and ASan/UBSan Stage0 2/2 SUCCESS.
11 independent native executable processes per STC workload:
S120 syscall-guarded R11 home, S118 rel8 JMP, S116 short
CMP+Jcc, S114 direct register/home arithmetic, S112
spilled INC/DEC, S107 accepted native anon tmpout baseline,
plus GCC C -O3, Clang C -O3, G++ C++ -O3,
Clang++ C++ -O3, rustc opt-level3 target-cpu=native.
All six native STC emitters selfhost their ACTUAL distinct
pure STC sources and full pipe error cleanup, not stale
code compiled with a newer compiler. Exact compiled
program ELF independently matched each corresponding
native STC emitter, including 8B smaller S120 relative
to S118 for branch,chain,dual. Four-stage framer/lexer/
parser/emitter runs via S107 O_TMPFILE->sealexe->pubtmp,
no runtime host C/Python/Bash, and no named intermediate
stage. Full independent exact 24B u64 outputs all matched.

Two independent GitHub runners each 15 profiles (branch,
chain, dual x n0,1,127,20000,100000), 11 executables,
5 randomized warmups+26 randomized timed full subprocess
and framed IO measurements per tool/profile. Per runner
4290 timed,825 warmups,825 exact boundary oracle runs,
combined 8580 timed,1650 warmups,1650 exact oracles.
All raw ns, exact SHA and tool versions in CI job logs.
GCC seeded runner Intel Xeon 6975P-C; Clang seeded runner
Intel Xeon 6973P-C; NO AMD external S121 claims.

GCC seeded n100000 native process paired median ns:
branch S120 531497 vs S118 537940 (S118/S120 1.01212x),
fastest external G++ 432856, external fastest ratio0.814409 LOSS.
chain S120 375993 vs S118 395104.5 (1.05083x),
fastest external G++468888, ratio1.247066 WIN.
dual S120425195.5 vs S118455151.5 (1.07045x),
fastest external GCC494496, ratio1.162985 WIN.
Clang seeded n100000:
branch S120516724.5 vs S118528018 (1.021856x),
fastest external GCC422314, ratio0.817290 LOSS.
chain S120416365 vs S118437278 (1.050228x),
fastest GCC501772, ratio1.205125 WIN.
dual S120468993 vs S118479724.5 (1.022882x),
fastest GCC516940, ratio1.102234 WIN.

S120 beats FASTEST among five externally optimized rivals
in 14/15 profiles per runner, 28/30 aggregate;
fivefold successes **0/30**. Do not infer hardware/compiler
causality from different hosted CPUs; do not promote
original C historical frozen V110/V117 5x success into STC.
S120 improved S118 at n100000 in all three groups on
both CPUs, but long branch still materially slower than
external fastest. S121 accepted as independent audit only,
S120 remains isolated experiment and NOT DEFAULT,
main unchanged and PRODUCTION NO-GO.

## S122 candidate — general pure-register if/else to branchless conditional select

S121 exact independent 11-executable native audit success
7c26a62f2601f2f2d2011884f874a8c275061818,
CI 48799152897 GCC/Clang2/2 SUCCESS, 8580 timed
full-process runs+1650 exact boundary checks; 28/30
fastest external wins but 0/30 mandatory 5x.
At n100000 on Intel 6975P-C S120 branch 531497ns
versus fastest G++432856ns, external ratio0.814409;
on Intel 6973P-C S120 branch516724.5 vs fastest
GCC422314, ratio0.817290. All prior STC variants
remain experiments, main untouched.

S122 forks exact pure STC S120 emitter and adds a
conservative IR codegen pattern recognizing small,
pure, full if/else assignment on SAME existing register
home destination with both alternatives:
getlocal lhs; getlocal rhs; compare (<,==,!=);
conditional forward branch to else;
getlocal dst; getlocal thenoperand; add/sub/xor;
setlocal dst; unconditional jump to end;
getlocal dst; getlocal elseoperand; add/sub/xor;
setlocal dst. Every home must already be proven valid
R8/R9/R10 or syscall-safe guarded R11 by S120.
All 13 IR opcodes, exact target indices, exact prior
fusion states (register comparison, short Jcc, direct
home arithmetic), matching destination aliases and
non-ambiguous CFG incoming labels are checked.
No embedded I/O, function call, hidden side effects,
memory-only operand, benchmark name, or runtime input
dependent recognition. All complex/unknown cases retain
accepted S120 exact ELF.

When the guard holds, emit 24 padded bytes of native
x86-64 machine instructions (three write64 words):
MOV RAX,dst; ADD/SUB/XOR RAX,thenoperand;
MOV RCX,dst; ADD/SUB/XOR RCX,elseoperand;
CMP lhs,rhs; CMOV inverse-predicate RAX,RCX;
MOV dst,RAX; NOP; NOP.
Unsigned < uses CMOVAE, equality uses CMOVNE, inequality
uses CMOVE. Scratch RAX/RCX are not allocated homes and
the pattern enters/exits with an empty evaluation stack.
The unmodified two branches were about 32B with
short Jcc; new 24B select is 8B smaller. All emitted
IR addresses and ELF sizing are adjusted in the existing
single cumulative offset pass: first8 at first getlocal,
second8 at second getlocal, no bytes for compare,
third8 at old conditional Jcc, 8B reduction there;
other then/else arithmetic and unconditional branch
are suppressed, with exact size delta. No unsigned
negative offset adjustment or extra runtime instruction
encoding. All input/output operators outside the pattern
and S120 R11 guards are inherited unchanged.

Dedicated S122 tests include 27 independent operator,
condition and alias patterns, 135 mathematical u64
boundary/random runtime checks, inverse CMOV byte
verification, 8B code shrink per exact case, nonpure
I/O/call false-positive fallback BYTE-EXACT to S120,
3 standard short conditional comparisons, long jump
and backjump parity, native compiler 2-gen fixedpoint
rebuild and 12-profile S120-vs-S122 randomized paired
full process+I/O timed runs (5 warmups+26 medians)
for independent GCC/Clang and ASan/UBSan Stage0.
If long branch n100000 fails to improve, RETAIN as
experiment and do not promote. External fixed 5x
acceptance remains open. S122 PREPARED CI pending.
Production NO-GO.

S122 EXACT pure STC branchless guarded if/else select experiment
ACCEPTED source 9db4045f5ecb38cd59cd194503e48a0235e34184, tree a11538d9ab62f9b3960c7028bbdd3d1a786dc2da,
CI 48801255808 GCC/Clang normal plus ASan/UBSan Stage0 native
2/2 SUCCESS. New native STC emitter
emit_bootstrap_branchless_select.stc retains all S120
R11 syscall/CFG guards and S107 O_TMPFILE native runtime.
It matches ONLY a complete pure if/else IR pattern with
two alternatives updating same already-register-homed
destination, all locals known and incoming CFG labels
checked; ADD/SUB/XOR and <,==,!= select, and emits 24B
x86-64 RAX/RCX scratch ALU + inverse-predicate CMOV.
If invalid/non-pure, old S120 emitted ELF is byte
identical; no hidden I/O, call or user-source identity
tricks. Original source trigger was a real security
bug: homes[args[i+offset]] accessed for literal operands
BEFORE validating exact getlocal shape, resulting in
array index guard exit76 on self-source. Corrected via
mandatory short==1 guard around ALL homes array
dereferences after full shape validation.
Old failed run 48800294075 and diagnostic runs
48800640520 / 48800902303 are not acceptance.
New exact acceptance 48801255808 validated 81 Stage0
alias/condition patterns per runner before selfhosting,
each of 4 configs 27 alias/operator/condition patterns
with 5 independent u64 seeds =540 total independent
CMOV mathematical oracle checks, 2 unsafe non-pure
byte-identical S120 fallback programs/config,
and exact 8B shrink in all matched pure if/else programs.
Other native S120 arithmetic 456/456 exact
independent u64 cases, 24 selfhost fixed-point rebuild,
20 old no-step ELF parity checks and existing S118
short JMP and S116 Jcc legacy regression passes.
Candidate selfhosted native lexer5384 B, parser28312 B,
emitter71192 B SHA256
8cf3882711b2e46c5f65a519998ba1d8237f337ac123644db4214fe9f4286dbc.
Self-source IR 101680B and emitted valid ELF 71192B
against independent declared ELF header, no output
truncation. S122 changes branch ELF SHA256 to
0a8baf0dcf43ae6398a9e11d6e65668fa7a2ff09befe4e2e3aa088ddb823e195
(8 B smaller than exact S120); chain/dual generated
ELF BYTE IDENTICAL to S120, so measured subpercent
time differences in chain/dual MUST NOT be credited
as novel codegen speedups.
GCC-seeded AMD EPYC 9V45 96-Core, n=100000
full native process+framed I/O paired median ns:
S120 branch447531 -> S122 210017.5 (2.130922x).
Clang-seeded Intel Xeon 6975P-C:
S120 branch505644.5 ->S122 240171 (2.105352x).
Each runner 12 profiles,5 randomized warmup+26
timed pairs per profile, total1248 native subprocess
measurements; accurate same runner only.
S122 performance is strongly favorable in branch
but full independent GCC/Clang/G++/Clang++/Rust
external S123 competitor acceptance is still PENDING.
Frozen V110/V117 fivefold criterion remains unearned.
S122 retained as accepted isolated experiment only;
default/main untouched, PRODUCTION NO-GO.

## S123 candidate — 12 independent native executables vs S122 CMOV

S122 exact native pure STC acceptance CI 48801255808
GCC/Clang normal and ASan/UBSan 2/2 SUCCESS. S122
emitter matches a single pure register-arithmetic
if/else and lowers to 24B x86-64 RAX/RCX scratch plus
CMOV inverse-branch condition, preserving syscall-safe
R11 and old control-flow fallback. Exact independently
selfhosted emitter71192B and 540/540 u64 alias cases
across four configs; byte-identical fallback for I/O
and CALL cases, branch program generated native ELF
shrinks 8B and other arithmetic kinds ELF unchanged.
At n100000 S122 branch relative to S120 native paired
process+I/O median: AMD EPYC9V45 2.130922x,
Intel Xeon6975P-C 2.105352x. 5x external competitor
credit still unearned. Production NO-GO.

S123 extends independently accepted S121 external
rival harness with exact native S122 emitter itself
(in own pipein/pipewait/error-drain wrapper), independently
selfhosts an accepted S120 emitter control from its
own exact STC source. Both are invoked by identical
S107 native O_TMPFILE anonymous-safe 7-argv driver
with same framer, lexer, parser, and zero staged files.
S107,S112,S114,S116,S118 remain independent genuine
native STC emitter workers and exact ELF hash controls,
so seven STC codegen versions in total:
S122/S120/S118/S116/S114/S112/S107.
Five external unchanged GCC/Clang/G++/Clang++/Rust
optimized -O3 native compilers; 12 total distinct native
executables per profile. All programs must match exact
independent 64-bit arithmetic oracle for 15 profiles:
branch/chain/dual x n0,1,127,20000,100000, every run.
Each runner 15*12*26=4680 measured full native subprocess
and framed input/output process durations, 900 warmups,
900 independent boundary oracle tests; both GCC/Clang
seeded runners 9360 timed,1800 warmups,1800 exact
boundary cases. Raw per-compiler medians/P95/P99/MAD,
CPU model, toolchain version and executable SHA256
recorded for honest independent rival comparison.
S122/S120 same-runner ratio distinct from fastest
external-to-S122 ratio; 5x claimed ONLY if true
against fastest of five rivals, no CPU cross-runner
causal comparison and no frozen V110/V117 C code
credit. Native self-host exact fixed-point + pipe
smoke independently checked under sanitizer Stage0.
No default/main promotion, production NO-GO.
S123 PREPARED, exact CI pending.

S123 EXACT native STC independent five-compiler rival acceptance
source 701838ff8a353e302484a315eb753e37505a2d3c, tree 09e1253a36bc634a8dca10e1e24806118f3218dc, run 48801713548
GCC/Clang normal + ASan/UBSan Stage0 2/2 SUCCESS.
Native S122 pure STC CMOV emitter is executed as its OWN
compile-produced pipe-draining error-reaping worker, not
merely an older emitter compiled with a new compiler.
Independent genuine STC sources for S120,S118,S116,
S114,S112,S107 each compiled to native emitter workers.
All seven STC versions use SAME anonymous S107 O_TMPFILE
framer/lexer/parser/emitter/driver chain, exact resulting
ELF SHA256 and 0700 publish, no named intermediate stage.
Five external GCC,Clang,G++,Clang++,rustc independent
optimized C/C++/Rust compilers with exact same S119 flags.
TWELVE actual native binaries per workload, 15 profiles
(branch,chain,dual x n0,1,127,20000,100000), each 5
warmup and 26 randomized timed full native process+I/O
measurements and independent 64-bit wrapping oracle
for every execution. Per hosted runner 4680 timed,
900 warmups,900 exact boundary oracle invocations,
combined 9360 timed,1800 warmups,1800 exact boundary.
Every 24B result exact. Job raw ns, SHA and tool versions
are printed in CI logs and treated as authoritative.

Different CPUs: GCC-seeded Intel Xeon Platinum8573C,
Clang-seeded AMD EPYC9V45 96-core; not same hardware,
do not treat seed-CC difference as causal compiler impact.
At n100000 Intel8573C medians (ns):
branch S122323866.5 vs S120697979.5 (2.155146x),
fastest external GCC560407, external ratio1.730364 WIN;
chain S122472826 vs S120477082.5 (1.009002x),
fastest Clang606688.5, external ratio1.283112 WIN;
dual S122592919.5 vs S120607550 (1.024675x),
fastest GCC656415, external ratio1.107090 WIN.
At n100000 AMD EPYC9V45:
branch S122233040.5 vs S120521928 (2.239645x),
fastest G++484728.5, external ratio2.080018 WIN;
chain S122310695.5 vs S120317425.5 (1.021661x),
fastest GCC525644.5, external ratio1.691832 WIN;
dual S122412947 vs S120414073 (1.002727x),
fastest GCC509770.5, external ratio1.234470 WIN.
S122 faster than fastest external rival in EVERY
one of 15/15 profiles in each runner; combined30/30
best-external wins, unprecedented exploratory full sweep.
Mandatory FIVEFOLD wins remain ZERO of 30/30, even
though external standard baseline is always slower,
and it is NOT sufficient to transfer historic frozen
V110/V117 2700-case C benchmark credit into STC.
S122 has actual codegen benefit for branch source only;
chain/dual emitted ELF byte-identical to S120, so any
internal time differences from identical ELF are noise,
not novel optimization evidence. All 1800 boundary
oracle cases passed, native selfhost/pipe smoke and
ASan/UBSan Stage0 PASS. S123 accepted as INDEPENDENT
PERFORMANCE AUDIT, S122 remains isolated experimental
codegen candidate, default/main unchanged and
PRODUCTION NO-GO; 5x objective still OPEN.

## S124 candidate — pure-register immediate MUL+ADD[/XOR] arithmetic IR fusion

S123 independent five-compiler STC audit ACCEPTED exact source
701838ff8a353e302484a315eb753e37505a2d3c,
CI48801713548 2/2 GCC/Clang success, 9360 full native
process timing runs, 1800 exact boundary checks, pure
STC S122 faster than fastest GCC/Clang/G++/Clang++/Rust
in 30/30 exploratory profiles, FIVEFOLD 0/30.
At n100000 S122 vs fastest external:
Intel Xeon8573C branch1.73036,chain1.28311,dual1.10709;
AMD EPYC9V45 branch2.08002,chain1.69183,dual1.23447.
NO production/main or frozen historical 5x acceptance.

S124 forks accepted pure STC S122 branchless emitter and
retains exact syscall-safe R11/CFG guards, direct home
arithmetic, 8-byte short JMP, and pure CMOV select.
NEW general optimizer before legacy right-fold fusion
matches main-function 6 IR operations:
GETLOCAL dst, CONST K, MUL, GETLOCAL src, ADD,
SETLOCAL dst; optionally GETLOCAL xor-src, XOR before
SETLOCAL giving 8 IR operations. All operand homes must
be preselected R8/R9/R10/R11; K must be nonnegative
<=2147483647 (sign-extending native IMUL imm32 exact).
Any overlapping prior fuse, power-of-two special lowering
or externally-entering jump label into interior rejects
the candidate. No benchmark variable-name/input identity
recognition, no memory/call/input/output side effects.
S124 writes one 8B padded native x86-64 instruction
per surviving IR: MOV RAX,regdst; IMUL RAX,RAX,imm32;
ADD RAX,regsrc; optional XOR RAX,regsrc;
MOV regdst,RAX. Destination register is not
modified until all input operands have been sampled,
so arbitrary aliases are correct with modulo2^64
wrap. Suppress two/three original opcode8B slots,
two/three raw IR slots suppressed; no guaranteed size reduction relative to already folded S122 (actual results below)
in cumulative offset/ELF calculation; preserve old
behavior for unrecognized patterns. Previously
accepted S122 branchless if/else remains untouched.
This is a genuine native STC compiler transformation
and has no runtime dependence on host C/Python.

S124 test_stc_muladd.py selfhosts fresh native S124
through two exact rebuilding generations, separately
selfhosts accepted S122 baseline, validates actual
native IMUL imm32 machine code bytes and independently
checks exact 64-bit wrapping results on S110 chain/dual
sources with 6 iteration lengths x4 boundary/random
triples, demands genuine smaller ELF. Three unsupported
immediate/operation patterns must remain byte-identical
to S122. Inherits all S122 27 branchless aliases x5
exact u64 tests, unsafe fallback and S120 R11 safety.
GCC/Clang normal and ASan/UBSan CI, plus paired 5
warmups+26 measured full native process+I/O samples
for all 12 arithmetic profiles on same machine
against immediate S122 baseline. Results determine
whether to RETAIN or REJECT the experiment.
Five independent rival 5x acceptance still UNPROVEN,
production NO-GO. S124 PREPARED pending actual CI.

## S124 verified but NOT PROMOTED — pure STC immediate multiplication ALU fusion

Final exact source 4d5828e1c0e704fba4c8d004e4e40581e3871859, tree f13b3f459a3d1c200c9b744e94f7a130b0cc4407,
CI 48803724050, GCC/Clang normal and ASan/UBSan Stage0 native
2/2 SUCCESS. New pure STC experimental emitter
emit_bootstrap_muladd.stc, successful exact two-generation
native selfhost fixed point (lexer 5384B, parser 28312B,
emitter 75544B SHA256
ff678738d49f28d76f22f234372d64035ff9ad91678999e71d0ad18313048e6c).
General native register-immediate MUL+ADD, optional XOR
matcher tested, with 48 independent math u64 oracle
cases per config for S110 chain/dual, 192 total,
3 exact unsupported-operation/out-of-range fallback
programs/config; inherited S122 branchless alias
135 independent oracles/config, R11 syscall guards,
prior 114 independent arithmetic oracles/config and
24 total fixed point component rebuild instances.
No wrong output, all ASan/UBSan Stage0 native acceptances
passed. Branch IR is untouched. For chain/dual, original
S122 already has an efficient right-fold fusion and
emits the SAME FILE SIZE as S124, despite different
machine code. Exact actual emitted ELF size in
independent chain S122 744B -> S124 744B,
dual S122 760B -> S124 760B. Never count
source-side suppressed IR slot bytes as novel bytes saved
relative to an optimized existing S122 compiler.
Chain ELF changed SHA256
5dd2b094f36dc9b8df5b94a28b7704cdd3ae62f7318bd7645883b7bd369a0615
-> 3d6fdb5d54986c881bdee6bf2356743c8933f49775edf6f01692d40339fa20d0;
dual
839ae52d417ad42b9f7db690c5a6436080d199d2ff3e3e7507afc4cf044e7982
-> 560701d784545367138dc5719395e2ca657a25fd77f14856d70d3d93211e0a80.
Branch generated ELF SHA256 identical to S122
0a8baf0dcf43ae6398a9e11d6e65668fa7a2ff09befe4e2e3aa088ddb823e195,
so branch runtime differences are RUNNER NOISE.

Paired randomized 5 warmups +26 measured full native
subprocess+I/O samples across 12 profiles per CPU,
624 timed per runner, 1248 total.
GCC-seeded Intel Xeon Platinum8370C at 100000 loops:
branch S122317800.5ns -> S124324104ns =0.980551x,
chain441260->444026=0.993771x (regression),
dual653333->648819=1.006957x.
Clang-seeded AMD EPYC7763 at100000:
branch S122411154->397488=1.03438x
(BRANCH ELF IDENTICAL, no optimization credit),
chain508541->510133.5=0.996878x (regression),
dual575721->572885.5=1.00495x (small win).
No meaningful improvement on the changed chain/dual
long-loop kernel: two are slower, two are within ~0.7%
faster, not robust enough for promotion. Across all
24 profiles S124 has 14/24 apparent median wins,
but branch ELF same and end-to-end noisy short cases
cannot be treated as convincing improvement.
First failed S124 runs 48802675004 /48802808427
were a test's incorrect assumption of guaranteed ELF
size reduction; scanner diagnostic run 48803545285
proved S124 fuse14=46, homes x/y/z=1/2/3, and no
optimizer non-application. Final acceptance test
updated to require actual byte-different chain/dual
ELF, with equal size permitted. No duplicate CI.
S124 accepted for correctness as ISOLATED EXPERIMENT,
REJECTED for performance promotion; accepted S122
and main remain unchanged. No S124 external rival
measurement is credited. Latest independently
accepted five-compiler STC comparison is S123
30/30 fastest-rival wins, 0/30 fivefold. Production
NO-GO, 5x frozen objective OPEN.


## S125 accepted isolated direct-register IMUL/ADD/XOR experiment

Exact source 71b79c75060a2c77de33548e4fafddfd15c2049e, tree f68cef1fa9c13fbb2ad0697dcf293a7d40bad55c, CI 48809079263 GCC/Clang 2/2 SUCCESS including sanitized Stage0. Pure STC direct destination lowering eliminates two padded MOV slots only if destination does not alias any later ADD/XOR operand. Otherwise preserves S124 scratch path byte-exact. Across four configurations 1152 independent alias oracles, 144 direct matched shapes, 144 exact alias fallback shapes, 192 separate chain/dual oracles, 12 unsupported-expression exact fallbacks. Native emitter 77160 B SHA256 b64e412d5eb8c45ebf177760baa203b486159eaa1b04afa376ac9123da44df97; lexer 5384 B/parser 28312 B exact fixed points. S122 chain 744 ->728 B, dual 760->728 B, branch unchanged. Chain ELF SHA256 bd8aaae8fb0d977503d1416593f91c83667ab318ea9c62c2b2bf65739bc22bfc; dual 72901fb33ed80c24a0703ecba2e65dc1c04b4c1c4606b120529fe131597bb5c8.

Both actual runners AMD EPYC7763. At 100000 iterations GCC-seeded chain 517966->450830.5 ns (1.148915x), dual 636899.5->507301.5 ns (1.255465x). Clang-seeded chain 524613->457307.5 ns (1.147178x), dual 638935.5->506849.5 ns (1.260602x). Branch unchanged binary, timing differences not codegen gains. 1248 timed native process+framed IO runs across 24 profiles. Small cases mixed; no Intel S125 measurement, no new external 5x credit. RETAIN experimental, no default/main promotion.

## S126 prepared — S125 exact native pipe worker vs S122 and five independent rivals

Wrap S125 in the exact S123 pipe-draining/reaping transformation, verify worker output byte-for-byte against standalone S125. Eight native STC executable controls/candidate (S107/S112/S114/S116/S118/S120/S122/S125), five external GCC/Clang/G++/Clang++/Rust executables, 13 total each profile. Require S122 branch parity and actual chain16B/dual32B reduction. 15 profiles/runner, randomized 26 timed +5 warmup samples and 5 independent boundary cases per binary. Raw ns/CPU/flags/hash provenance. Expected 10140 timed and 1950 each warmups/boundary cases across two runners, not accepted until observed. Production NO-GO; frozen V110/V117 target remains open.


## S126 exact independent rival audit accepted; S125 retained experimental

Exact source 3fcc557be32bb185a94245b9847dacdb37317a9d, tree fe283770222854f20e2743d99893a25b7341b2af; CI 48809517563 GCC/Clang 2/2 SUCCESS. Both hosted runners Intel Xeon 6975P-C. Native STC-only pipe worker SHA256 96b97b039790048a02a0e9df2ce3effdd6157d6a2edda1e7ba72c5a86142ee4b, exact standalone S125 output parity and S122 control. Branch/chain/dual candidate ELF 728 bytes each. 13 executable controls, 30 total profiles, 10140 timed runs, 1950 warmups, 1950 independent exact boundary executions. Independent recomputation from raw positive finite ns samples found zero missing/duplicate profiles, sample-count or median/ratio discrepancies. S125 faster than fastest independent GCC/Clang/G++/Clang++/Rust in 30/30 profiles; 5x 0/30. At 100000 iterations GCC-seeded branch 253225 ns vs fastest GCC 442499.5 ns (1.747456x), chain 305097 vs G++ 477798 (1.566053x), dual 293718.5 vs G++ 500818 (1.705095x). Clang-seeded branch 254092.5 vs GCC 447305 (1.760402x), chain 302155 vs G++ 468539 (1.550658x), dual 297392 vs GCC 503932.5 (1.694506x). S122-to-S125 same-runner chain 1.218567x/1.248470x; dual 1.465047x/1.434714x; branch binary identical. S125 accepted as improved isolated candidate; fixed V110/V117 5x gate not run/accepted by this audit. Main unchanged; production NO-GO. Next: explicit fourth-home R11 direct-immediate ALU instruction coverage, alias/fallback/CFG edges and full frozen profile port; no production promotion.


## S127 exact R11 fourth-home direct arithmetic audit accepted

Source e9a472a804170ed3dbed4a6f5a07bc38904bd5c2 tree 13939af090c5f0daf018fec2a26511938ec7a55f, CI 48810193685 GCC/Clang normal and sanitized Stage0 2/2 SUCCESS. 120 forced R11 arithmetic shapes/config at imm0,1,17,127,128,2147483647; 72 direct R11 exact opcode shapes and 48 scratch alias fallback identical ELF/config. Four configs 288 direct shapes,192 fallback shapes,2400 independent u64 oracles,36 syscall/input/call clobber oracles. No production promotion.

## S128 packed native IMUL imm8+ADD correct, retained experimental

Source 97b90ddb5d9b30c75f5813b189274f092d218dcb, tree c8b69f7bf9110ea20076433c0bb897e96507c0f5, CI 48810370993 2/2 SUCCESS. Pure STC pack two instructions into one 8B slot for non-aliasing direct home expressions with unsigned immediate 0..127. Other shapes preserve exact S125. 3456 independent alias oracle cases across four configs; 32 explicit S125-relative packed shapes and 40 exact fallback cases. Emitter fixed-point 77864 B SHA256 af99fcfa3d998ac278403d838813a29f932707180b17fd5941194d665bbac2ec. Chain 728->720 B SHA256 1db6cd961d990d0f342c914e07642998c34b1163820f02f51fb9bc2bede52479; dual 728->712 B SHA256 a070a1720b8efac87123c4ee6a8014f334fa617e28de7e26f30ab431ab46c372; branch identical. Note legacy JSON true_native_padded_IMUL_imm32 label in inherited test is stale for new packed opcode; actual exact byte assertions use 0x6b imm8 + ADD, and 0x69 imm32 for fallback. 1248 raw paired samples/24 profiles independently recomputed, zero missing/duplicate or median mismatch. GCC seed AMD EPYC9V74 n100000 chain 1.008560x dual 1.010677x; Clang seed AMD EPYC7763 chain 1.003963x dual 1.068100x. Small-profile results mixed; branch identical, no codegen gain. S128 correctness/code-size accepted, performance promotion not granted; Intel and external audit pending. Production NO-GO.

## S129 prepared: S128 exact native pipe audit vs S125 and five rivals

14 executable variants/profile; independently regenerate S125 and S128 from actual native STC sources; exact pipeline parity; branch identical, chain8B/dual16B smaller than S125; 30 total exploratory profiles, expected 10920 timed samples and 2100 warmups/2100 exact boundary executions, not yet observed. Mandatory fixed V110/V117 5x remains open.


## S129 independent audit accepted; S128 still experimental

Exact source eb978ffecd0fc7b7443abeaade8bf23fe9c93d11, tree 7d50d31f25f68038528189d6bc95de834df2fda0, CI 48810762350 2/2 SUCCESS. Both hosted runners AMD EPYC7763; exact native pipe worker SHA256 b1201fe8f5852efac53da1e63d870fcf616cd9f3dff1d2545638d79e8cfe8a83. 14 variants, 30 profiles, 10920 timed raw ns, 2100 warmups, 2100 independent boundary executions. Independent re-evaluation of every sample, median/P95/P99/MAD and fastest/S125 ratio: zero discrepancies. S128 faster than fastest external GCC/Clang/G++/Clang++/Rust 30/30, 5x 0/30. GCC-seeded n100000 branch 408011 vs G++693072 ns (1.698660x), chain448195.5 vs G++726994.5 (1.622048x), dual417653.5 vs GCC706150.5 (1.690757x); Clang-seeded branch408131 vs GCC697479.5 (1.708960x), chain459558 vs G++739732.5 (1.609661x), dual427567.5 vs Clang703975.5 (1.646466x). S125-to-S128 hot chain 1.018206x/1.006093x, dual1.052797x/1.059552x. Branch binary identical, no speedup credit. 5/10 changed profiles per runner improved; no robust global promotion. Frozen V110/V117 5x gate not run, Intel missing, production NO-GO.

## S130 prepared — actual packed R11 instruction audit

Force fourth home, compare exact S125 for aliases and wide immediates, require full packed R11 IMUL imm8+ADD eight-byte opcode at imm0/1/17/127; require 128/INT32_MAX byte-identical S125 fallback. Clobber tests reject both wide and packed R11 forms across syscalls/calls. Correct inherited misleading imm32 log label in new test. Acceptance pending CI.


## S130 exact packed R11 audit accepted

Source ceffb98ece78ac0a72a1e983635cd10630938582 tree 7f5703ad632ed3f3269159702d5284f00fce5a02; CI 48811997217 GCC/Clang 2/2 SUCCESS including sanitized seeds. 192 actual packed R11 imm8+ADD shapes, 96 exact wide fallback,192 exact alias fallback,2400 independent u64 cases,36 clobber cases across 4 configurations. No production promotion.

## S131 prepared: MOV/LEA strength reduction

Candidate source introduced at eb731f099894a71b28ffbd4a21586e8057002ca8, tree b09aaee2acda51bf99332b7d4856f53dc0ed04cc. Replace direct alias-safe IMUL for 0/1/2/4/8 by MOV or scaled LEA; optionally pack XOR in same 8B slot. Other expressions retain S128 exact bytes. Initial CI 48812220041 0/2 because report indexed pathlib.Path instead of joining path; both jobs reached the final S131 report after self-rebuild, opcode and oracle assertions, but initial run is NOT accepted. Fix report only, rerun via new source SHA. No performance claims yet.


## S131 native MOV/scaled LEA accepted, no speed promotion

Corrected exact source 87a018a06733798cdd498254b3f49af797c418c1, tree 3ab16d639709c4c0daf5ed2fceabfbc12439bdda; CI 48812461546 GCC/Clang normal+sanitized 2/2 SUCCESS. Native STC emitter fixed point 80240 B SHA256 96df3ff1b007f8585a4babeed7188553c144e22496067a1dd2da5a37301d56a9. Across 4 configs 6720 independent u64 cases, 480 scaled LEA shapes,120 MOV shapes,420 shrunk XOR shapes,1640 exact S128 fallbacks; first failing run 48812220041 retained, report-only Path join corrected. No targeted performance measurements; keep experimental.

## S132 prepared — fixed V110/V117 native STC compatibility census

Unmodified 130 classic fixture sources and same six final inputs per case (preserve RNG draw order), separately compiled native S131 from pinned Stage0 ladder; independent ordinary C reference with GCC/Clang. 4 shards per seed, report per exact fixture stage and input/output hashes. GF2 original 15 frozen rows, independent matrix oracle checks frozen checksums, actual native executions capped at 2^20 iterations; larger rows explicitly BLOCKED, never credited. No classical or GF2 timing, no all-five-rival or body/compile/native-process acceptance. Census CI success only means complete reporting, not correctness or production GO. Next use uncovered rows to direct native compiler/algorithm port.


## S132 fixed classic correctness accepted; GF2 bounded only

Source c85c955f89fca762de3bf8d8f2ae51241e5b5fc0 tree 994901404e932138286c5a64801ad6e228419a6c CI 48812999755 8/8 SUCCESS. All 130 original fixture sources compiled in GCC and Clang seed configurations, 780/780 final input oracle checks each, 1560/1560 total, no missing fixture indices, no mismatch. AMD EPYC7763/9V74 and Intel Xeon6975P-C/6973P-C. GF2 8/15 per seed passed; 7/15 each BLOCKED_FULL_WIDTH_LOOP_BUDGET. No speed acceptance. S133 introduces strict single-output xorshift IR guard, native STC polynomial jump kernel, 64 mathematically derived powers tested against all basis vectors, byte-preserving fallback; separate native rewrite stage, not default compiler integration. No claims before CI.


## S133 full-width GF2 exact jump accepted

Source 2db5d874b5d71975e2a2243ffb1eb506dc671296 tree 9ecbd992fe44b3b62fa7b2f4221971a9ec234591; CI 48864079775 GCC/Clang 2/2 SUCCESS. All 15 original GF2 rows passed per seed, including seven formerly blocked. 736 boundary/random oracle executions, 8192 polynomial basis checks and 2318 exact nonmatch/truncated/malformed/trailing IR fallbacks across seeds. Native rewrite SHA256 8a97335d0f6a561b7cf29181fcac97e63849240c6808b7dc9b2d46ada3699577; kernel ELF 5320 B SHA256 ced2e34033af9cb68e1ab609f86c108f9fdc63dac6d651ac42e2c2c6fe5770f5, previous loop ELF712 B. 130 classic and 15 GF2 unique fixtures separately correct, not a unified default or 5x acceptance. S134 native pipe integration with atomic publication, exact classic parity and historical strong GF2 rivals; process/native process/compile measured separately, body not yet implemented. No performance promotion.


## S134 native pipe and frozen GF2 process/compile audit accepted

Source 102a7f205fd4d4702179d8dcf62761a60309384c tree 4fd5a189db96445d0467e5e408584aece2e29e0d CI 48864525529 2/2 SUCCESS. 260 exact classical ELF parities, 30/30 frozen GF2 native oracle cases, invalid input rejection/collision preservation; no C/Python/shell runtime compiler stage. Native kernel SHA256 ced2e34033af9cb68e1ab609f86c108f9fdc63dac6d651ac42e2c2c6fe5770f5. AMD EPYC9V74 and Intel Xeon Platinum8573C. Independently audited 23820 raw samples incl 60 compile; no stats/ratio discrepancies. Compile 3.609916ms vs GCC82.336185ms (22.808338x), 3.359383ms vs GCC71.625895ms (21.321146x). Process 30/30 wins 0/30 fivefold; native 30/30 wins 0/30 fivefold. Body NOT_RUN. Dense near-period cases weakest, native 2.17–2.48x. S135 adaptive forward/inverse polynomial selection, period basis proof, direct small forward/backward paths and zero short-circuit; same-runner S133 exact control. All performance acceptance remains NO-GO.


## S136 prepared — original classical process and compile baseline

Independent of pending S135; accepted S134 native pipeline and S131 emitter, exact per-fixture ELF parity. All 130 original fixtures, six final correctness inputs, original final[-2],[-3],[-1] timing inputs (empty calibration only [-2]); five unmodified GCC/Clang/G++/Clang++/Rust reference builds with original optimized flags, 5 randomized compile samples, 31 pipe and 101 native launch samples, original launcher. 12 shards per seed. Per-source/ELF/command/CPU/raw statistics receipts. 129 scored workloads, 387 scored profiles per seed, empty calibration excluded. Expected 9360 independent output executions across seeds, 7800 compile samples including calibration, 144336 wall and 470256 native process samples including calibration. Body timing NOT_RUN, full fivefold NO-GO. CI reporting completion is not performance acceptance.


## S135 exact adaptive forward/inverse GF2 accepted as isolated improvement

Source a3706f666265eb72bc391c195c19cc3c09f6df64 tree 473a414c40a4aafb1bfa749a084708487972750e CI 48869289516 GCC/Clang 2/2 SUCCESS. 30/30 frozen GF2 oracle cases, 896 boundary/random cases, 16384 forward/inverse polynomial basis checks, 128 period identity basis checks, 2318 exact nonmatch fallbacks, 260 classical ELF parities. Native kernel 10248 B SHA256 c532aeb6d63022e5fb2b8d63e3c6b3660f4ef66712ff01d3668d57a60b6eef79 (S133 5320 B); rewrite standalone SHA256 7091eaf162a5d58d2eb135310f34d7b9d9484621f9fba25bda5ad8f51ce02ece, pipe SHA256 23a34f72df54919f8ca2a7088493f4abd13ee45fd004003c741d1161ca7d19f9. Independently audited 27780 raw positive timing samples incl 60 compile, zero stats/ratio discrepancies. AMD EPYC9V74 and Intel Xeon6975P-C. Compile ratios vs fastest GCC 19.079755x and 20.085957x; both 5x PASS. Native/process both 30/30 wins, both 0/30 fivefold. Native max ratio Intel4.314567x, AMD2.905078x. S133-to-S135 exact same-runner native ratios for n=2^63-1, MAX-33, MAX-1, MAX: Intel 1.699640/1.664406/1.689239/1.755792; AMD 1.161205/1.151023/1.165133/1.166073. Other profiles mixed near parity; no claim of universal speedup. Body NOT_RUN, frozen full gate NO-GO. Retain S135 isolated for dense exponent improvement; S136 classical audit independently pinned to accepted S134 pipeline. No default/main promotion.


## S136 exact classical independent baseline completed

Source 6f161e26e12e0284cf31e15df5518c1d2ce09805 tree bf94a49b08d2225b32771bda965b4f858457826b CI 48869483352 24/24 SUCCESS. All 260 fixture builds across seeds and 9360 independent outputs passed. Independently audited all 622392 raw measurements, all median/P95/P99/MAD and fastest ratios, zero discrepancies. GCC/Clang scored 387+387 process profiles, 129+129 compile workloads; 736/774 wall wins,735/774 native wins,0/774 fivefold for either. Compile 257/258 fivefold; Clang-seed hash6 0.406003x anomalous/needs paired remeasurement. Worst native array_state 0.000548908x, array0.000789930x, large22 0.005658137x, largegold0.005730721x, largeneg0.007971125x. Body NOT_RUN. S137 targets exact original array and array_state IR forms with affine exponentiation; no broad/general optimizer claim. Candidate chain retains adaptive GF2 and exact other classical bytes. Independent 4x4 matrix oracle, brute checks and all five rivals; baseline slow S131 measured separately 5 samples. No promotion pending CI.


## S137 guarded array affine accepted

Source 620f844b9af2a79a53010e47ef09dd84df7cc3b5 tree 9f53a6a0d7c9e551f0b7fbdd95afee8bb7d4dd13 CI 48872715742 2/2 SUCCESS. 396 independent 4x4 matrix oracle cases,28 brute checks,9294 exact fallback streams,256 unchanged classical ELF parities,30/30 adaptive GF2 frozen cases. Native array ELF1832 B SHA256 90c6d2d22601efb351dfec9aec950da4cc361c5060b97d00c8708f7e51a4dace, state2000 B SHA256 063d0582456d1a4b47ae9f13de2ece3107dafb6b9388ced1e6b357893f1098b2. At n32749, separate five-sample old S131 wall medians over new 31-sample wall median: AMD EPYC7763 465.090739x/461.630685x array/state; Intel Xeon6975P-C 448.353682x/438.575290x. New native fastest-rival ratios AMD2.702166x/2.422401x Intel3.994142x/3.242325x. All12 new profiles win,0/12 fivefold. Guard exact original IR only; not general affine optimizer. S138 isolated test emitter adds validated raw-clock markers to measure body boundaries, no production change, 21 original frozen profiles per seed (15 GF2+6 array), exact unmarked output parity and negative IR admission. Candidate CI pending.


## S138 native raw-clock body audit accepted

Source 332f2012d58669285e9d532d9385a7d1b4a29496 tree 8098127266891e8e182c720fc8a2a15e55a20e7d CI 48873357624 2/2 SUCCESS. Benchmark emitter SHA256 00eccedbf69fc2c5038aa9e256e8e8752bb94a13c3ca8d932679c1b185f8166d, 260 unmarked classical ELF parities, 12 negative marker rejections,8 clock smoke. All 25452 raw timings independently audited, zero discrepancies, 42 profiles,3 fastest-rival body wins,0/42 fivefold. n32749 AMD EPYC9V45 array621 vs441ns,state11397 vs4337ns,GF2 5368 vs681ns; Intel Xeon8573C array832 vs422ns,state25487 vs5895ns,GF2 10690 vs1210ns. Timer overhead included. S139 targets exact common scheduled/large IR form (9 frozen sources), arbitrary runtime u64 stride using floor-sum parity, 128-bit product by 32-bit limbs and restoring division; independent Python arbitrary-precision oracle, nonmatch byte parity, existing S137/S135 integration and S138 body audit. No fixed benchmark values or speed claims before CI.


## S139 failed — preserve exact rejection

Source 01e58ddee1d444085bf3ee136f92beafd43dfea2 tree 2285225002162d34c776675d9fb6d85c69515f83 CI 48883501586 0/2. Both seeds fail first full floor path n=256, words (256,6250411408478653282,974152318281172293,3841895690148760537,17472591755428379324); stride=1, expected 0. No S139 acceptance or performance credit. Independent authoring-side arithmetic simulation of exact limb and restoring division returns zero; native differential root cause unresolved. S140 diagnostic compares exact S107/S131, fuse-disabled, homes-disabled, both-disabled, and power-mask-disabled emitters; logs native actual/status and per-bit trace. Diagnostic-only, not a production emitter or optimizer promotion. Main untouched.


## S140 exact fault isolation accepted (diagnostic only)

Source 97bd4239ea17a92497d576d2f94bead10e235b6c tree 37dc580cda9da1091f35d7dad834d44e6e58e01e CI 48889852174 2/2 SUCCESS. S131 0/18 native probes, SIGSEGV for all; S107/nofuse/nohome/raw/nopow each 18/18 PASS, 90/90 across controls. Raw and nopow 129-word traces exact on both seeds; S131 zero output. Root candidate found by source inspection: fuse28/29 short comparison matcher verifies right register home but not left; fuse28 lowering computes homes[left]-1, thus zero home underflows into invalid ModRM encoding. S141 adds both-home predicate in ordinary, pipe and timing emitter; exact S139 fault replay and mixed stack/register comparison regression; all frozen floor cases and prior outputs; same-runner body/process rivals. No production promotion before CI.


## S142 isolated checked native wide quotient prepared

Independent primitive experiment based on candidate S141 guard, not promotion. Opcode 44 main-only, arg0, stack (hi,lo,divisor)->quotient, 32-byte x86-64 checked lowering, divisor=0 or hi>=divisor exits75 before DIV. Rel32 checked to existing exit helper. Big integer independent oracle, quotient/remainder and live stack sentinel, negative IR, 134 unchanged source ELF parity, repeated native self-build. Public parser and production integration intentionally absent. S141 acceptance remains separate; no speed credit before floor integration and actual body measurement.


## S141 short-CMP register home guard accepted

Source 3ac120da78581fff95bb1d8a9c5808dd1c6f3233 tree 86c0b9b0cf2363f6d928fc2b4f10f14464d163f6 CI 48890248525 2/2 SUCCESS. Exact prior SIGSEGV reproduced on S131; fixed kernel returns zero on both seeds. 672 mixed comparison checks PASS, 168 old failures reproduced, 6 changed comparison programs per seed. Fixed native emitter SHA256 516ea225f722999194a77a0cd994315fd3b1fecdfe7812ff8ad6d6a5150eb8b5. Full S139 floor correctness now accepted: 576 unbounded integer oracle cases,200 brute checks,3270 exact fallback streams,108 frozen changed-case outputs,1452 collateral frozen baseline matches,242 collateral ELF parities,30/30 adaptive GF2 cases. Candidate ELF3016 B SHA256 f6e285c94779ee5284a12913f1d91d9aeb00c0fb812b7ef040dbd46090871eaa. Independently audited 25254 raw ns samples, zero errors. Both runners Intel Xeon6975P-C. All18 wall and native wins,0/18 body wins and 0/18 fivefold in any category. At n16777216 old S131 separate five sample wall over current 31-sample wall: 58.859/59.336x large22,47.591/48.517x largegold,56.657/53.361x largeneg. Body large22 23338/23763 ns vs2008/2054ns; largegold262824/264367ns vs10462/10394ns; largeneg38061/37572ns vs1930/1962ns. Restoring division remains primary candidate bottleneck; S142 primitive pending. No AMD comparison in this run, no production promotion, full fivefold NO-GO.


S142 first source 5550e6e02d15c8ec5a81ab8a2a8790d91a71596c CI 48890602116 0/2, rejected diagnostic IR2 at compile stage after quotient/rejection loop. Existing write64 requires a single stack item; sentinel left live across write64 violated validation. Correct test stores quotient then sentinel into two existing locals before output; primitive unchanged. Failed receipt retained. Pending rerun on distinct source SHA only.


S142 second source 10145bff15819ba6f9dbabc68eef99c14b83a2b6 CI 48890796447 0/2: IR2 still invalid because SET (op8) also requires d==1; two sequential SETs cannot consume a depth-two expression. Third candidate combines live sentinel with quotient using XOR (5) to depth one, stores XOR, independently computes quotient/remainder, recovers sentinel via second XOR. All prior valid/invalid division loops retained, intermediate receipt added. Primitive source unchanged. No acceptance until full pass.


## S143 prepared — hardware checked quotient floor integration

Exact native parser software kernel 359 IR operations; restoring division region [270,331) replaced by 11 checked quotient and modulo remainder operations (309 total). All incoming branch targets checked and remapped. Quotient is floor((hi*2^64+lo)/m), remainder lo-q*m modulo 2^64, correct since remainder<m. Existing 32-bit limb product retained. Ordinary, pipe and clock emitter integration; same-runner S141 body and native control on all nine large profiles, all frozen original output checks and broad independent oracle; no production promotion. Separate SHA and workflow from S142 correction. S142 acceptance must be checked separately before combined acceptance.


## S142 exact checked quotient accepted

Source 1b4ea9c2ab8885cd0affc87f31412a92741f604c tree 3925ad815e955f52ffe583cf22ce6a2f834db4f6 CI 48891524019 2/2 SUCCESS. 1324 quotient oracle,1114 invalid runtime divisions controlled exit75,512 quotient/remainder/live-sentinel cases,8 negative IR admissions,268 prior source ELF exact parities. Primitive ELF SHA256 e563ff495b8e47c34e97be9807ad6319b50fa4976a483a5fb5164adedcc5991d; native emitter SHA256 031987bd32a60feabb975dc1bf9a8545ce197535494cd0b17d85d6cb4edf245f. First two failed test admissions retained, no primitive source change. S143 integration on distinct SHA pending. S144 isolates opcode45 main-only unsigned multiply-high, 8-byte pop rcx/pop rax/mul rcx/push rdx/NOP padding, 1348 boundary/random products each seed, independent full integer oracle and live expression sentinel, unchanged DIV44 and all prior source outputs. No new public syntax or default promotion; no speed credit until integration measured.


## S143 checked-DIV floor integration accepted

Source 7955e8e32c8f9a4c96e21684fddf61190bbf228b tree 533039cb01f64132debaabd7678ec380d9714277 CI 48891721260 2/2 SUCCESS. Both AMD EPYC7763. 576 independent bigint oracle cases per candidate/control pair across seeds,200 brute checks,3270 fallback streams,108 frozen changed outputs,1452 baseline output matches,242 collateral ELF parities,30 GF2 frozen. Software359 IR ops -> hardware309, 3016->2784 ELF bytes. New ELF SHA256 6eb2f044fd4aca28382dd1183e2f379f31430d686a7fc98e9d529ed7eaa47f37, body de56153c3af25c5ac14f99213acebf3d72c7a331ee99ee0ca1a4aadbf5b9f99a, software body 684b4e61f78fc05f664f93cfdf95d989ce7cc969a719187fcfff806081b6aa6c. 29448 raw timing samples independently audited, zero discrepancies; S141 paired body and native wins18/18, body gain2.442073–5.504690x. n16777216 GCC/Clang seed paired body gains large22 2.676312/2.660410x, largegold5.501228/5.504690x, largeneg3.903706/3.886737x. Native vs fastest external18/18 wins, wall18/18 wins, body0/18 wins; all fivefold gates0/18 vs external. At n16777216 GCC seed body large22 6843 vs1824ns, largegold34615 vs8786ns, largeneg7394 vs1903ns. S144 isolated native multiply-high pending; no Intel result for S143; no production promotion.


## S144 unsigned multiply high accepted

Source 5e415062e4d3bb857cd22d0451abc4c099688064 tree 6a13caa9a06e40d854d992cb7949b9e302d71a44 CI 48891953648 2/2 SUCCESS. 2696 multiply-high and 2696 low/high/live sentinel oracle cases,8 invalid IR,256 retained DIV44 checks,268 prior ELF exact parities. Native MUL-high ELF SHA256 868f167b82164f42befc1b7d547d68fe2e103fdbbd7f6605cb57dade5c4d6bfa, emitter SHA256 286e6566565ac159b2b52d782a8c295f9bead1b54caa5154abd0f7509b7535ff. S145 integrates exact S143 limb multiplication [193,247) replacement with 8 operations (MULHI + low MUL), preserving carry-in add, all other operations, 309->263 IR ops. S143 exact ELF and clock hashes pinned for same-runner body and process controls. Public parser unchanged; candidate CI pending. Full fivefold remains NO-GO.


## S145 exact MUL-high floor integration accepted

Source e27bb6d9ff075b66309938db9dc72ed2c91db02e tree 07a6fe0ee593a5e65899b50d490e5e40ef16f78e CI 48892226743 2/2 SUCCESS. AMD EPYC9V45 and Intel Xeon8573C. 576 bigint oracle cases,200 brute,3270 fallback,108 frozen changed outputs,1452 collateral baseline outputs,242 collateral ELF exact,30 GF2. Floor ELF2448 B SHA256 6ef91a3cafadeed7d7970b12aef88d9df3ea4aa9e7494e3402647e00042d73c5, body dab1f0d3068e4254780a62e50ad0914435f70632d809e80b63757f8e87db705b. 29448 raw samples independently audited, zero discrepancies. S143 paired body18/18 wins, native17/18 (one 0.998376x). External wall/native18/18 wins, body0/18, fivefold0/18. n16777216 AMD body large22 3475/1563ns, largegold16415/6560ns, largeneg3476/1592ns; Intel6520/2227ns,33098/12312ns,6709/2295ns. S146 generic full-period skip: for s=ctz(stride), r=ctz(n), low s bits constant; odd n yields x mod 2^s; even n cancels low s, bit s is n/2 parity, bits s+1 through s+r-1 cancel. Start at bit 2^(s+r) (wrap to zero terminates). Quotient normalization uses one checked DIV and recomputed remainder per coefficient, not two modulo operations. Independent authoring bigint skip check 652 cases PASS, native tests pending, exact S145 paired controls. No benchmark-specific inputs or production promotion.


## S146 exact period cancellation accepted

Source e4dc53e7e70471945c62dcc5a651d49b36371af6 tree 2d62f0bad371d93d3d527640659e33af51be70bf CI 48967551602 2/2 SUCCESS. AMD EPYC7763 and Intel Xeon6975P-C. 540 period edge tests,576 oracle,200 brute,3270 fallback,108 frozen changed outputs,1452 collateral outputs,242 collateral ELF exact,30 GF2. ELF2504 B SHA256 7a9f6edb1b5b45102253facc8e37c74e0f8c981ae03f86a19f5184b91ac98f13, body bfe283cb90515ba5651b20f9783cb1f65844dad55e49e50887c80e8e36a05761. 29448 raw samples independently audited, zero discrepancies. S145 paired body18/18 wins, native10/18, external process18/18, external body5 wins/1 tie/12 losses, all fivefold0/18. n16777216 paired AMD large22 3.334865x, largegold1.491738x, largeneg2.216216x; Intel3.636710x/1.917655x/2.501754x. S147 adds AND opcode46 main-only, 8B stack lowering, replaces lowbit loops with x&-x and first floor normalization with mask and parity, reverses negative strides using same multiset identity. Authoring-side execution of exact transformed IR against bigint oracle 629 cases, native independent tests pending. No public parser or production promotion.


## S147 native mask and reverse stride verified

Source 5c374c5b99bef81e3224ad2e0db2e34195d53c72 tree e3657e1e01384fea618af6c50269f5225ead9c6f CI 48968443056 2/2 SUCCESS. AMD EPYC9V74 and Intel Xeon6975P-C. 1122 native AND,8 invalid IR,540 period edges,576 bigint oracle,200 brute,3270 fallback,108 frozen changed outputs,1452 collateral outputs,242 collateral ELF exact,30 GF2. ELF2864 B SHA256 e58c59ba1796675fa00461feaf4897e498ce0978daebd5c9110d218e9f2f9af5, body 00bd9ec163d5df85c9fcf9a67110079995e42e1c3c98ba9c2efac0950729a1ac. 29448 raw samples independently audited, zero discrepancy; S146 paired body7/18, native8/18, external wall/native18/18, body12/18, fivefold0/18. Retain as correctness-verified experiment, not universal speed promotion. S148 introduces op47 (a,n,b,m)->q, explicit remainder local; op48 (hi,lo,m)->q, explicit remainder local. Exact depth/local/main checks, controlled zero/overflow exit75; no public syntax. Hardware MUL+ADD+ADC+DIV with remainder store, no second multiplication or separate carry loop. Main floor step breaks on q==0, equivalent to y<m; no benchmark-specific input assumptions. Exact IR 325->280; authoring IR bigint oracle 629 cases passed, native acceptance pending.


## S148 fused DIVREM verified

Source 96c01f781fc5614b2bc5faf3d09241d411a3f883 tree 17c57b84c00ce1cf309642e663dd73c7f4ac11db CI 48969919898 2/2 SUCCESS. AMD EPYC9V74 and Intel Xeon6975P-C. 2790 checked quotient/remainder,2002 controlled runtime rejects,16 invalid IR,540 period edges,576 bigint oracle,200 brute,3270 fallback,108 frozen changed outputs,1452 collateral outputs,242 collateral ELF exact,30 GF2. ELF2592 B SHA256 6d749bc288cd86d55b82e5417a6950dd8ce9b9b8b6edb6c303956f811f8df80b, body 2ac65f1684b42abb9aeb26af6513590ecab212275b64eef2c3de08a3f279259a. 29448 raw samples independently audited, zero discrepancy. S147 paired body18/18, native8/18; external wall/native18/18, body12/18, fivefold0/18. n16777216 AMD large22 1231 vs1843ns, largegold8612 vs7802ns, largeneg1111 vs1892ns; Intel1222 vs1760ns,9786 vs9483ns,1130 vs1723ns. S149 generic op49 floor_sum parity (n,m,a,b)->p, zero modulus exits75, saved R8-R11, exact depth check >=4. 144B native register loop; independent authoring-only assembler/disassembly and actual machine-code ctypes harness 11776 positive-modulus oracle cases passed (assembler not used in native compiler or hosted candidate execution). S148 exact IR [197,263) replaced with 8 operations, retains initial mask normalization and prior parity. 280->222 IR ops. Hosted independent oracle, live homes and eval-stack sentinel, zero/negative admission and same-runner S148 controls pending. No public parser or production promotion.


## S149 register floor parity accepted

Source 1ea073b19dc4fcf14635d708f99a30972d64f87f tree 0280f766775a752d34956a25a434494d4c195332 CI 48975056953 2/2 SUCCESS. Both Intel Xeon6975P-C. 9216 floor oracle,9216 live homes/stack,16 zero-modulus rejects,6 invalid IR,540 period edges,576 bigint oracle,200 brute,3270 fallback,108 frozen changed outputs,1452 collateral outputs,242 collateral ELF exact,30 GF2. ELF2248 B SHA256 970b7c677bb1f4d68d6209b64f44f232dd6caea08bde1a9d237c5796be92d13b, body 4a745078335a3172ce576403530304fa31bd3994659f11ce3ae27af04749f64c. 29448 raw samples independently audited, zero discrepancy. S148 paired body13/18, native15/18, external wall/native/body18/18, fivefold0/18. At n16777216 GCC seed large22 1158 vs1745ns, largegold8443 vs9445ns, largeneg1144 vs1737ns. AMD not measured in this run. S150 adds generic main-only opcode50 (n,x,stride)->xor progression, exact 336-byte register block, preserves RBX,R8-R15, no syscall or external call, no zero divisor (normalized Euclidean invariant); handles zero, small n, reverse stride, period cancellation, initial mask and all bit loops. Local actual machine-code ctypes harness 4792 oracle cases PASS; authored bytes SHA256 bb88836e3dbb62008d8cc4849d9fb9133f8fe5d64b21dc53b263abea035d96a0. Replaces entire exact 222-op floor IR with 25-op input/affine-expression/op50/output IR, retains exact 102-word source guard. Hosted oracle, live homes, invalid IR, frozen and paired S149 audit pending. External assembler used only in local authoring, not native compiler execution. No public syntax/default promotion.


## S150 full register XOR progression accepted

Source dcbc203cc8fa6d85a58029c19d929c3c6f8b617c tree f9a495db83e9e0eedc4357b5e6e4ccf3835149c3 CI 48977085695 2/2 SUCCESS. Both Intel Xeon6975P-C. 9584 opcode50 oracle and live homes/stack each, 6 invalid IR, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen changed outputs, 1452 collateral outputs, 242 collateral ELF exact, 30 GF2. ELF1008 B SHA256 2d49457b3efe9314d6e0ed677b8b85e399fdbabc8b8d8035c43bb90e13c9182c, body dec157689dbffbbe28747fb9b440be7876e102370806b244eb78e8f8044930db, emitter fb7ef4d97829b9c4307eec9372105dcca5c051807d4d3fbbfb74801a227d2f2b. S149 and S150 raw timings independently audited 58896 samples total, zero median/P95/P99/MAD discrepancy. S150 paired body18/18 wins (1.186–2.894x), external body/native/wall18/18 wins, fivefold0/18. GCC seed n16777216 large22 521/1754ns, largegold7058/9457ns, largeneg448/1734ns. AMD not measured on hosted S150.

## S151 quotient-one experimental candidate

General Euclidean post-swap normalization has a>=m>0; subtract m and compare remainder to m to identify q=1 without overflow. For b>=m use same guarded operation. Other quotients retain original DIV. Opcode50 normal/pipe/clock block 368 bytes SHA256 abc30ef1f82ed9e15172ee5cc185b3e1c5709295d9ab7903c8b9a1556d152eae. Local AMD EPYC9V74 actual machine-code oracle 8728 cases PASS against arbitrary-precision floor sums and small-n brute force; S150 control also matched. Hosted test and performance pending. S150 exact emitter, ELF and timed ELF pinned as same-runner controls. No public syntax or production promotion.


## S151 correctness accepted, performance rejected

Source 40637cf89f586d6b0ea5a8838982973150b6e79b tree f1b50597c84b068338cda1a3431bbcc178023442 CI 49001587702 2/2 SUCCESS. AMD EPYC9V45 and EPYC7763. 9584 opcode50 oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1040 B SHA256 b77ec14c02ad55d92231a2b703d94c79037aaa1c1cf75885897d6c9586054193, body be2bc149e61aca9679aa1287225c76109ff29b2c055e046c8ab0b306f049e462, emitter 16f8350fe52d364617b39bc92cbb2a3cc96a7cfe8d4376c5f3f5bcba01e574cd. 29448 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S150 paired kernel3/18 wins, native4/18; external body/native/wall18/18, fivefold0/18. Do not promote quotient-one path; S150 remains performance baseline.

## S152 checked upper-prefix and terminal-floor candidate

Independent from S151 quotient-one path, derived from exact S150 block. Normalize stride sign, then compute last=x+(n-1)*stride using unsigned 128-bit MUL and ADD/ADC. Only if no u64 wrap, highest differing endpoint bit determines varying low mask via BSR; constant upper prefix contributes once iff n odd. If overflow, retain all-ones mask and full bit loop. On Euclidean descent n=1, remaining floor-sum parity is floor(b/m)&1; no normalization of a or extra product required. Register exchange replaced by three moves using dead RDI. 432-byte block SHA256 4a4c12df418fa9e64ce048724f21cd1ad2618e04981eacb983d7a1ed7e2af04f. Local AMD EPYC9V74 actual machine-code checks 31051 unique bigint oracle and exact S150 matches, plus direct brute force for n<=258. Separate native batch microbenchmark uses repeated calls, not official process/kernel/rival measurements. Hosted normal/pipe/clock rebuild and exact S150 paired audit expanded from three to all nine original shared-source profiles; targeted power-of-two endpoint, wrap and reverse-stride checks. No promotion until hosted performance and correctness evidence. No production/default/public syntax change.


## S152 correctness accepted, partial kernel improvement

Source 25b7583c1569e0837ac02c660d298cf181fe5391 tree 77e34c41686f7badfbcf2f9d025c5f02c935a7c3 CI 49004348352 2/2 SUCCESS. Intel Xeon6975P-C and AMD EPYC7763. 58006 native oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1104 B SHA256 b6d4b088f2870637d8f6216ee90b35a43b0e6fcc3a9528e81bc181608b955521, body d72e8a9334d982bb6875ef068dcc81441544f865d0112de42a42f946d0d7b5ca, emitter bf14d37b354ab255a4532bf06fab743c20662a9578fb0074a799bf2ab5e96f1f. All nine shared-source fixtures, 54 paired profiles, 88344 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S150 paired kernel42/54 wins, 8 ties, 4 losses, native21/54. External kernel26/54 wins, native/wall54/54, kernel fivefold2/54 (Intel largeneg n1048576 5.618729x and n4194304 5.506494x), native/wall fivefold0/54. Intel largest largeneg 4.997143x does not qualify. No universal promotion; S152 is experimental kernel baseline for S153.

## S153 signed power-of-two progression closed form

For nonzero signed stride with abs(a)=2^s, reverse negative stride modulo u64, preserve low s bits iff n odd, and calculate high quotient sequence by XOR of consecutive prefix F(y+n-1) and F(y-1), F(t) in {t,1,t+1,0} by t mod4. Shift result back with u64 wrapping; valid for every n and s=0..63, including full periods. General stride retains S152 calculation. New block 568 B SHA256 28e01f2348db8df7af4f929c14121188be6f2c0f740fc98925c3009f909100b8. Local AMD EPYC9V74 actual machine-code oracle and exact S152 19438 unique rows, small-n brute force additionally verified. Native repeated batch call ratios S152/S153: stride1 10.154x, -1 9.690x, 2^31 9.664x, -2^31 8.336x, 2^63 2.311x; stride -3 0.944x regression, others near parity. Not official kernel/rival measures. Hosted full nine-fixture audit and exact S152 control pending; all prior prefix-edge tests retained, targeted signed-power-of-two cases added. No production/default/public syntax promotion.


## S153 correctness accepted, partial kernel improvement

Source 274d1109cec40644011cab71cd305aa09c753d41 tree 44cada8270a2453e14ea2560f81f219119f97a1c CI 49006025856 2/2 SUCCESS. Intel Xeon Platinum8573C and AMD EPYC7763. 89178 native oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1240 B SHA256 2259b5f105844eb516e7148dfd5337f96c2011a926948695f2e27a1152bc71f2, body 35f2e97cff1ae61fba4ef7ca39c330568ccfe9094d6de54e2cb843d280818d3d, emitter f9cc3ccea2a971979073966a33e6dd5cef38d894ffc27add6d3a1df9a54ba672. 88344 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S152 paired kernel29/54 wins, 3 ties, 22 losses, native17/54. All 24 signed power-of-two target profiles improved. External kernel47/54 wins, 5 ties, native/wall54/54. Kernel fivefold3/54 (all three Intel largeneg cases), native/wall fivefold0/54. CPU models differ from S152 historical results; only within-run comparisons are paired. No universal promotion.

## S154 checked 32-bit Euclidean descent candidate

At normalized initial step n and m <= UINT32_MAX imply a,b<m. After a Euclidean swap old m becomes a and b<old m, new m<=old m; check n|a upper bits before entering narrow descent. In narrow loop a*n+b <= (m-1)*n+(m-1) < m*(n+1), with n,m<=UINT32_MAX: 64-bit product/add fits, quotient <=n and remainder<m. Narrow state is closed under descent. Normalize a unconditionally after a swap (a>=m>0), preserve n=1 terminal shortcut and original 128-bit wide fallback. 704-byte block SHA256 6f8b22529afcea429abb29e971aefee2adbba29a9be7795a2198ecc26061e5b1. Local AMD EPYC9V74 tested six candidate variants across 8896 unique bigint oracle inputs each; final candidate and S153 matched 25729 unique extended oracle inputs. Repeated native batch ratios for selected candidate: stride22 1.173x, -3 1.140x, golden 1.020x, mixed 1.048x; power-of-two and zero within ~2 percent lower in this run. No external performance claims. Hosted exact S153 paired controls, preserved old corpus and new 32-bit edges pending. No public syntax/default/production promotion.


## S154 correctness accepted, performance rejected

Source 045d6e49ea86199e097004a613bc2bb9c97da3c8 tree b57202e14275375a134416ef8243388cf1d54756 CI 49007908374 2/2 SUCCESS. Intel Xeon Platinum8573C and AMD EPYC7763. 100226 native oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1376 B SHA256 5e9013b63e5fd623befaf3377815c3c481b9ae06040ae9bbe439259524fb87f1, body 0b986cceed142a4ea3bdad2fbfe8bc1d31746b591ef4e4cf23f83f7f0624c104, emitter c653adf25b0d5fb83c546a22269731973f771ee88c8ed7107ccd2fe685ce54da. 88344 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S153 paired kernel8/54 wins, 18 ties, 28 losses, native19/54. Largegold 0/6 improvements. External kernel51/54 wins, 1 tie, native/wall54/54, kernel fivefold1/54, native/wall fivefold0/54. Do not promote narrow descent. Retain S153 as paired control.

## S155 reflected normalized floor-sum slope candidate

Derived from S153, not rejected S154 narrow path. For 0<=a,b<m, if a>m-a, replace (a,b) with (m-a,m-1-b) and XOR parity of n*(n-1)/2 (low bit of n>>1). Identity floor((a*i+b)/m)=i-floor(((m-a)*i+m-1-b)/m) for all i>=0. This ensures slope<=m/2 before next multiplication, reducing Euclidean steps. Subtraction comparison avoids overflow. Following swap old m>=new m>0, unconditional a normalization safe; retain n=1 shortcut and original wide division. 608-byte block SHA256 3e33a28ade9ec668d83186acb8bbe566b016a26b76ecd6fadd89df52a727e3cc. Four alternate implementations plus S153 control verified on 8896 oracle cases per implementation; selected candidate and S153 match 25729 extended unique rows. 4096 register/stack ABI checks. Local AMD EPYC9V74 repeated batch ratios S153/S155: stride22 1.224x, -3 1.196x, golden1.367x, mixed1.348x; zero/negative-one up to ~2% slower; other closed forms near parity. No official external performance claims. Preserve exact S154 test corpus and add reflection boundary cases. Hosted exact S153 paired acceptance pending. No public syntax/default/production promotion.


## S155 correctness accepted, partial kernel improvement

Source abc2276035f668f076d6de1f5a5888b8636cbd10 tree 760a4725093c5016ac2b7de9b23a9e6a186214e0 CI 49010659964 2/2 SUCCESS. Intel Xeon6975P-C and AMD EPYC7763. 111386 native oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1280 B SHA256 edc1976cb262daab4057d149d55f45ec718be4c629ac94ef62b90d014da728f4, body b6e78dd6ab59a6f25184fef7382cb6c033eec523048da2e9146119674c2306b9, emitter 5404380128ba876d3edf9591db61fa6850c1e7861b13e5ac2ed5f73bdd385e5e. 88344 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S153 paired kernel27/54 wins, 12 ties, 15 losses, native15/54. Largegold 6/6 gains 1.120-1.210x; largeneg 0/6 gains. External kernel49/54 wins, 4 ties, native/wall54/54, kernel fivefold2/54, native/wall fivefold0/54. No universal promotion. S155 experimental comparison control for S156.

## S156 reflected terminal parity and b quotient-one candidate

Derived from S155. At normalized reflected a<=m/2 and 0<=b<m, for n=2 parity is [a>=m-b], for n=3 XOR [a>=m-b] and [2*a>=m-b]. No multiply/divide, and 2*a<=m so addition cannot overflow. n=1 is handled earlier; n>=4 original product route. For b>=m, let r=b-m; if r<m quotient is exactly one, reduce b to r and XOR n parity without DIV. Otherwise original DIV. No changes to wide fallback or power-of-two route. 672-byte block SHA256 0a1a8699d829d58a5aa91e18730afd80178d6c27ec2e607c5b7644e250aa30e6. Four variants each passed 8896 independent oracle rows on AMD EPYC9V74, selected tail23q and S155 passed 25729 extended unique oracle rows, selected candidate passed 4096 register/stack ABI checks. Repeated batch median ns: stride22 120.54 ->110.71, golden1658.86->1618.46, -3 68.72->64.64, mixed962.23->930.69. Some closed forms ~0.4% slower; local timings not official acceptance. Retain full old seeded corpus and add terminal-focused edge inputs. Hosted exact S155 comparison pending. No public syntax/default/production promotion.


## S156 correctness accepted, performance rejected

Source ffd43ca00b6f98718cd3e92ff382de35c95f9deb tree 370718b7230a031929e59b63e16d30ff797256be CI 49011567909 2/2 SUCCESS. Intel Xeon6975P-C and Xeon Platinum8573C; no hosted AMD result. 130238 native oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1344 B SHA256 77009d0499c6d24510b8df2413292192158fc9760c63db5b24d7f3c96e7cb291, body 0d62f76b93aaae5b5350c4b3b7e0b5ccb18650e5eb7f6daa9753b4b2f1383556, emitter 5c59d516a9b4f130aaf1bc4b2d5ddb7e80426e6e05526f9891702c8d011c0cf3. 88344 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S155 paired kernel10/54 wins, 2 ties, 42 losses, native32/54. Largegold0/6 gains. External kernel50/54 wins, native/wall54/54, kernel fivefold2/54, native/wall fivefold0/54. Retain S155 as paired control; do not promote S156.

## S157 first modulus shift/mask candidate

Derived from S155, not S156. In each outer bit iteration m=2^k, normalize and reflect slope as before, compute unsigned 128-bit y=a*n+b, then r=low(y)&(m-1), q=SHRD(low(y),high(y),k). Since 0<=a,b<m, y<m*(n+1), q<=n<=UINT64_MAX, and k<=63, quotient fits. k=0 implies a=b=0 and y=0. Save/restore RCX containing prefix mask; zero quotient terminates bit, otherwise original Euclidean swap/normalization path. Subsequent arbitrary moduli still use exact DIV. 696-byte block SHA256 56db38fdd8c039b5e445256c0f62fd9f18d91db58f74452c809798c22a038902. Local AMD EPYC9V74 three variants passed 8896 independent oracle rows each; selected shiftstack and exact S155 matched 25729 extended oracle rows; selected candidate passed 4096 register/stack sentinel checks. Native repeated batch median ns S155->S157: stride22 104.49->85.30, golden1592.81->1568.20, -3 70.64->62.55, mixed895.33->810.68. Closed forms within 0.5% of baseline in selected batch. Not official external performance measures. Preserve S156 corpus and add first-shift boundary tests. Hosted exact S155 comparison pending. No public syntax/default/production promotion.


## S157 correctness accepted, partial AMD kernel improvement

Source 90583d4d64408bd91d457131ec85e29512f25176 tree 8ddea0f89c2e48ba7e2c0054de4558a1b2689a2d CI 49014546853 2/2 SUCCESS. AMD EPYC9V45 and EPYC7763; no hosted Intel result. 140738 native oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1368 B SHA256 86010694222a9b7f5e196827ae7c4cb904454685c9f6e55fa733763f18effb06, body ca8deca4b1218c9e29d9e60fcbc0ea1f58397ac6e823a52e55763bdf02d6cd8e, emitter 2c62f0a0d3106dcc70f34133ac2b95beb2c5be909075f463662ca03a3ff8bf5a. 88344 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S155 paired kernel21/54 wins, 21 ties, 12 losses, native6/54. Largegold5/6 gains. External kernel52/54 wins, native/wall54/54, all fivefold0/54. No universal promotion. S157 experimental reference for S158.

## S158 four independent scalar lanes candidate

Derived from S157. Non-power-of-two short progression for 12<=n<256: initialize four u64 values x+j*a, four XOR accumulators, increment every lane by 4*a modulo u64. Process floor(n/4) groups and consume n mod4 remaining elements in order. Preserve scalar n<12 and all long and closed-form algorithms; reassembled branch layout can alter their timings. No new register clobbers or ISA requirements. 832-byte block SHA256 533f4690929132ad9b81fa27fc7c1e1eca665a4f374b1dab3bd7a0c2bc38f00f. Local AMD EPYC9V74: 13 implementations including exact S157 control, 7177 unique oracle rows each (93301 total executions). Selected quad and S157 additionally matched direct brute force on 12642 short inputs; 4096 selected ABI checks. Final 11-round randomized-order native batch medians S157->S158 ns: short arbitrary stride n127 38.36->23.14, short22 n127 38.94->22.91, long22 28.12->26.21, golden2176.43->2158.95, -3 125.72->124.62, mixed2185.96->2146.76, one4.20->4.34, zero4.07->4.06. These are local repeated calls, not hosted/rival acceptance; long differences small and noisy, closed-form one regression observed. Other division variants not selected. Full earlier corpus retained plus every short length and boundary. Hosted exact S157 audit pending. No public syntax/default/production promotion.


## S158 correctness accepted, partial short kernel improvement

Source d059acdd88fa263b9aecba294da44b44d45a9341 tree e4a30667d7b8ced0b58271b8d909c393b1f62fce CI 49022613850 2/2 SUCCESS. Intel Xeon Platinum8573C and AMD EPYC7763. 149510 native oracle and live homes/stack each, 6 invalid IR, 540 period edges, 576 bigint oracle, 200 brute, 3270 fallback, 108 frozen checks, 1452 collateral output checks, 242 collateral ELF exact, 30 GF2. ELF1504 B SHA256 49912aad9aa9022151b152244af0b031061d9c122b86e691609634493895cbf4, body 22e012a436d6f2406fa59fda2421bbe1a7254e9abd672fc8cf49bbbe1ae4bd8e, emitter 4a59a18eaa27f4cdde71ce3117b81b3838fccc7207c815adfdbff3735b03c6eb. 88344 raw samples independently audited, zero median/P95/P99/MAD discrepancies. S157 paired kernel21/54 wins, 14 ties, 19 losses, native19/54. Scheduled n127 improved 1.122x Intel and 1.044x AMD. External kernel51/54 wins, 1 tie, native/wall54/54, all fivefold0/54. No universal promotion.

## S159 SSE2 eight-element short progression candidate

Derived from S158. For general stride 48<=n<256 use two 128-bit vector lanes of two u64 elements, two independent accumulators and broadcast 4*a increment; unroll two groups (8 elements per loop), reduce XOR and consume n mod8 scalar elements. Preserve all touched XMM0..4 with 80 bytes of unaligned stack storage, restore before tail. Other lengths and closed forms retain S158 semantics; no AVX requirement. SSE2 baseline x86-64. 1064-byte opcode block SHA256 41db7ca3f245fe2ebadfb8a7b43d15969fda207f9e91949fb99990903dbd708d. Local Intel Xeon Platinum8573C: initial SSE2 extension, compact, hybrid four-element and selected hybrid eight-element variants each matched independent oracle and exact S158 for 18512 unique inputs. Selected candidate 4096 ABI checks with GPR/stack and full 128-bit XMM0..4 sentinels, including 2048 inputs with n in SIMD dispatch interval. 11-round randomized-order native batch medians S158->S159 ns: n63 arbitrary 14.122->11.518, n127 stride22 26.950->19.805, n127 arbitrary 27.738->19.681, n255 stride22 50.700->39.290; n12 5.041->5.217, n15 5.471->5.636, n31 8.930->9.470, long22 38.359->40.415, stride1 n127 4.658->5.003. Local measurements include wrapper overhead, not official external benchmarks. No AVX2 candidate implemented this turn. Hosted exact S158 audit and prior full corpus plus SIMD edges pending. No public syntax/default/production promotion.


## S159 hosted FAILURE retained

Source 5792e87dfd9d103c6ea245d8e010454daffde458 tree a3db4406070b0807255fffe14ebae97594310659 CI 49030715159, GCC job150813767755 and Clang job150813767894 FAILURE. Both passed pinned bootstrap, AND561, DIVREM1395, floorparity4608 then failed test_stc_floor_xorprog_sse2.py:424 exact opcode count/digest assertion. No S159 hosted opcode oracle, ABI or score acceptance. Three source word sequences equal the pinned 1064-byte block, local binary SHA256 41db7ca3f245fe2ebadfb8a7b43d15969fda207f9e91949fb99990903dbd708d. Actual emitted bytes not in old log; root cause not yet established. No rerun of failed SHA.

## S160 compact SSE2 candidate and exact failure diagnosis

S158 remains exact comparison reference. Three saved XMM registers rather than five, one packed two-u64 lane and four unrolled iterations per eight elements, 48-byte SIMD stack save, scalar remainder; dispatch 48<=n<256 unchanged. Other paths retain S158/S159 algorithm. Block1008 B SHA256 94b0bc25fc1f9565338ed318043fac41e7deb6b8cebb6e15f46f60fe86c480f8. Local Intel Xeon Platinum8573C exact S158/compact candidate 18512 oracle rows PASS and 4096 ABI checks PASS. Native batch median ns S158->S160: n63 arbitrary 16.524->12.802, n127 stride22 29.057->24.852, n127 arbitrary 28.478->23.590, n255 stride22 57.755->50.583, n31 8.615->9.493, long22 38.803->47.198, golden4171.866->4328.574. Local only; known long-path regression, no performance promotion. The reduction under1024 is an experiment, not a proved fix for S159. Hosted test reproduces S159 output without executing its unverified opcode, logs SHA/count/offset/actual bytes and ELF sizes, verifies all three S160 source blocks, enforces exact generated block and header size, tests actual emitted block with independent assembly sentinel harness. No relaxed candidate acceptance. All prior deterministic oracle cases retained. No public syntax/default/production promotion.


## S160 hosted FAILURE retained; diagnostic stopped before receipt

Source 05c5af8d65a3c671c74441236b4d1b52af7f0ece tree 824ca4f3e1484264b05dc336470b12db55b46fc2 CI49032294734 GCC150818896180 and Clang150818896597 FAILURE. Both passed AND561, DIVREM1395, floorparity4608 then failed oldblock159 SHA assertion at line448 before either emitted-byte receipt. No S160 hosted native oracle/ABI/benchmark acceptance. This does not establish an emitter length limit. Independent local Python hashlib over exact GitHub fixture hex: S159 1064 B 41db7ca3f245fe2ebadfb8a7b43d15969fda207f9e91949fb99990903dbd708d; S160 1008 B 94b0bc25fc1f9565338ed318043fac41e7deb6b8cebb6e15f46f60fe86c480f8. Both match existing literal pins. Local Intel Xeon Platinum8573C actual native shared-library wrappers for these exact blocks: 2064 input cases per block (1040 short length brute+bigint cross-check and 1024 full-width random), 4128 candidate executions PASS. No fresh local performance measurements or full bootstrap claimed. Hosted inconsistency unresolved.

## S161 independent pin preflight and emitted output diagnosis

No new native algorithm or pin change. Keep S158 exact benchmark reference and both previous failed runs. New audit verifies fixture AST and all three emitter variants against literal pin, independent Python hashlib and sha256sum, prints actual hash/length/source SHA and full mismatching bytes before assertion; isolated preflight before C stage0 and again in full harness. After native rebuild, print both generated ELF receipts and actual hash values before strict digest/count/header assertions. Preserve all prior deterministic oracle, SIMD ABI and five-rival acceptance gates. New workflow only triggered by its own test/workflow changes. No duplicate failed SHA run, no public/default/production promotion.


## S161 hosted FAILURE retained; incorrect literal pins isolated

Source 664efbe61614997eff6f66268557be35291dee26 tree 3ea28f67bedf49dfa319938b0e5e5f149ef2aa2b CI49033101956 GCC150821516865 and Clang (see run jobs for exact job identity) FAILURE before Stage0. Eight source/fixture comparisons per job matched byte-for-byte; all 16 pin assertions failed. Hosted Python hashlib and external sha256sum agree for both candidates. S159 1064 B actual 6d32d3e678994b5837393b7549b4072d37d0664fb1ecf9c7b3762ef0945ce241, previous 41db7ca3f245fe2ebadfb8a7b43d15969fda207f9e91949fb99990903dbd708d. S160 1008 B actual e25af6a453a783d0637cd015b4bdfb4a5ca55a1dbd806ad84b51be6c6b947af3, previous 94b0bc25fc1f9565338ed318043fac41e7deb6b8cebb6e15f46f60fe86c480f8. Independent JavaScript SHA-256 implementation over fetched GitHub fixture bytes (standard empty and abc vectors checked) independently reproduced both actual values. Hosted raw hex matches fetched fixture for all four sources per candidate. Prior local reported hashes contradict repository/hosted/independent calculation and are not accepted as exact provenance. No emitter length limit proven. No S161 native or performance acceptance.

## S162 corrected independent opcode pins and strict recovery

Only new test, workflow and ledger; no emitter or algorithm change. Correct the two literal pins using independent recomputation, not dynamic acceptance. Preserve failed S159/S160/S161 records and old fixtures. Verify all source variants, Python/external digest, exact ELF block and length for both candidates. Reject 26 mutated byte sequences per candidate (24 bit flips at first/middle/last byte, truncated, appended); 52 negative checks per preflight. S159 scoped 1040 short-input brute-force/independent oracle execution only after exact emitted-byte checks. Full S160 candidate oracle/ABI/benchmark remains required, exact S158 control preserved. No default or production promotion. No new local performance claims.


## S162 exact hosted FAILURE retained; source-byte semantic defect

Source 6ea769ecce99a5ed6d1b4b5790260c2549c00859 tree 03c96fceceee6c3771e6233813d7e432ae317441 CI49033979809 GCC150824330390 and Clang150824330097 FAILURE. Both preflight invocations per job 8/8, 52 mutation rejections each; both generated S159/S160 ELF blocks exact at offset296, header lengths1592/1536. Per job S159 scoped1040, S160 SIMD ABI4096 PASS. Both full oracle fail at row (1,2,18446744073709551614). No full native or score acceptance. Historical correct local pins had been computed from different bytes, not from the committed bad bytes. Actual root cause: offset93 REX49 rather than REX4d changes imul r8,r14 into imul rax,r14 in negative power-of-two normalization. Local exact good-to-bad single-byte mutation reproduces both hosted hashes; local actual execution witness returns0 for both bad blocks and2 for both correct blocks. This supersedes the incomplete stale-pin-only diagnosis; S162's repin correctly identified bytes but did not fix the semantic defect.

## S163 single-byte REX repair and regression gate

Create six new emitter variants, each changes exactly one opcode byte at offset93 from49 to4d, leaving historical emitters untouched. Repaired S159 1064 B SHA256 41db7ca3f245fe2ebadfb8a7b43d15969fda207f9e91949fb99990903dbd708d; repaired S160 1008 B SHA256 94b0bc25fc1f9565338ed318043fac41e7deb6b8cebb6e15f46f60fe86c480f8. Exact local Intel native shared library wrappers: 10657 distinct rows (negative power-of-two strides for every exponent, boundary lengths and x, 1024 random full-width rows) with 21314 repaired candidate executions PASS against independent integer oracle. Both bad witness returns0 and good returns2. No new local timings. New harness verifies historical bad source words equal the single-byte mutant across all six old variants, validates six corrected sources and both fixture pins, retains strict ELF byte and size assertions, adds 5824 signed-stride regression executions per repaired candidate per job plus exact witness; preserves prior oracle, ABI, five-rival and exact S158 control. Prior failures unchanged. Hosted acceptance pending; no promotion.


## S163 exact hosted correctness accepted; SIMD performance rejected

Source 80670d4efd18ed7e7333f666c997ca92221b7cee tree cc5e0d45c1a145d7bbdf97add118d137d6b4c6fc CI49036537383 2/2 SUCCESS AMD EPYC9V74/7763. 156854 oracle and live homes/stack each; signed23296, S159 scoped2080, SIMD ABI8192, mutations208, 242 unchanged collateral ELF, GF2 30. Candidate ELF1680 B 0afab654902793d6fcab8c3e79b401d2de8992e06df062b0c765ee8b996d6495 body703dfeeaf5e27f198c682062bd4c2d6a4cfa46645a77601282f63f9d1e9625cd emitteraf78efe0d58af2454bdb811fb4d8cff340d08d93788cf95cfeff47c2730016ee. 88344 raw ns audited zero statistical discrepancies. S158 paired kernel15 wins19 ties20 losses, native0 wins; external kernel52/54, native/wall54/54, fivefold0. S158 remains performance control; no Intel S163 hosted data.

## S164 scratch-register closed forms

S158 generic scalar fallback exact bytes (prologue3..30 and generic195..831), remove redundant full-save closed-form path. n0/n1, zero stride and signed power-of-two progression resolved using RAX/RCX/RDX/RDI/RSI scratch registers before saving nine other registers. Negative stride reversed modulo u64; constant low bits preserved for odd n; prefix XOR difference in shifted domain with truncation. Block840 B SHA256 1eeec9214c5d5d39d3e0c6523919bd5a035c021bb5cc37be8374576e3d34de6d; independently recomputed from exact generated prefix and fetched S158 suffix before blob creation. Initial manual transcription mismatch caught before commit, corrected via byte-slice construction. Local Intel Xeon8573C actual native oracle 18158 distinct inputs each for S158 and two candidates, 54474 executions PASS; selected4096 ABI PASS. 13 randomized rounds discard3 native batch median ns S158->S164: zero2.382->1.685, one4.248->3.151, negative4.525->3.073, pow2 4.886->3.126, negpow2 4.424->3.395, n1 4.630->1.578, short26.355->27.219, large22 44.426->42.836, gold3962.284->3974.208, neg3 23.932->22.577. Local only, short regression and noisy gold difference; no universal promotion. Preserve S158 corpus, S159 SIMD edges and S163 signed regression set, add leaf edges and strict preflight. No production promotion.


## S164 exact hosted correctness accepted; performance rejected

Source f57fdb0fd9e482d8acdb20e02614d5b5aa3c299d tree 0deba788217a4df7fb5e565e16e792d927882d6e CI49039045028 2/2 SUCCESS AMD EPYC9V45/7763. 164772 native oracle and live homes/stack each, 6 invalid IR, 540 period, 576 bigint, 200 brute, 3270 fallback, 108 frozen, 1452 collateral output, 242 unchanged ELF, 30 GF2. ELF1512 B 0baaf4d9878a83ad2c2e98fd8506b24c353b2456cf8ec34daba6e74d47e7def1 body a29f605a4c7439bf03fea17d0ba9bffbb0fb7a36edd71f763978f3c96d83ce3e emitter 94861f952d544041ded5d1c21af8df49ed1db1bb9dc63913234cd2888b846454. Raw 88344 ns independently recomputed median/P95/P99/MAD no discrepancies. S158 paired13 wins18 ties23 losses; native6 wins. External kernel47 wins3 ties4 losses, native/wall54/54, fivefold0. No Intel hosted acceptance. S164 correctness reference for next experiment, not performance promotion.

## S165 guarded Euclidean quotient-two normalization

After reflected reduction, previous modulus R10 >=2*new modulus R9 >0 because slope <=m/2; both subtractions fit unsigned64. If remaining R10-2*R9 < R9, quotient is exactly two and its contribution to parity is even; retain remainder and skip DIV. Otherwise execute exact old divide/quotient parity path. No benchmark-specific guards or ISA requirement. Candidate assembled from exact S164 disassembly with branch relocation, 864 B SHA256 ecc1e941e37dc6ed9a0e47470062e0aaf26e21baeb8c616168093134d0c8c64b, independently recomputed before blob creation. Local AMD EPYC9V74: 12905 distinct oracle cases, exact S164 plus reassembled control plus q2/q23/q23cmov =64525 native executions PASS. Selected q2 4096 independent ABI+oracle checks PASS. Native batch 13 randomized rounds (first3 discarded), varying x each call, S164->q2 median ns: gold2645.561->2485.944; mixed2060.040->2009.726; stride22 58.354->51.639; neg3 16.729->17.140; short22.474->22.477; one3.265->3.253; zero2.993->2.992. Reassembled control gold2602.582, mixed2055.169, 22 48.065, neg3 16.739; branch layout affects timings. No claim of universal improvement. q23 variants not selected due other profile tradeoffs. Retain all prior corpus and exact S164 benchmark control, add quotient-boundary rows, strict source preflight. Hosted acceptance pending; no production promotion.


## S166 independent product quotient-one candidate (S165 hosted still active at preparation)

Parent 7b7f0c90c8b78a1c504b988aa52cb5f356b7541e, S165 run49100012825 retained; no duplicate dispatch. Semantic base and benchmark control S164, not S165: independent candidate while S165 is under acceptance. For noninitial Euclidean product y=a*n+b, if high half zero, y>=m and y-m<m, q=1 and remainder=y-m. Next n=1, modulus=a>0; jump directly to existing terminal path, avoiding first DIV. Otherwise keep existing division and swap. All tests retain exact S164 comparison and S165 quotient corpus; extra product boundary cases added. Candidate872 B SHA256 9bc4636d5ac8e5f0fd816068295e8bca3f3950a7526751635a391c3ef413320a, local Python hashlib and independent JavaScript recomputation agree. Local AMD EPYC9V74: 12905 unique oracle inputs each over exact S164, S165 q2 and 5 new variants =90335 native executions PASS; selected oneprod 4096 extra ABI+oracle PASS. 13 randomized-order native batches discard3; median ns S164->selected: gold2616.880->2586.254, mixed2134.823->2073.081, stride22 58.495->54.915, neg3 19.247->18.440, short22.479->22.478, one3.265->3.266, zero2.994->2.995. S165 q2 gold2489.108 and mixed2028.289 faster locally, but 22/neg3 slower64.646/20.866. No universal promotion; hosted acceptance pending. Do not advance active experiment branch until existing run completes. No public/default/production promotion.


## S165 exact hosted correctness accepted; performance rejected

Source 7b7f0c90c8b78a1c504b988aa52cb5f356b7541e tree12701fdf8294b1ffc2d257c5bdfdc82bd845ee37 CI49100012825 2/2 SUCCESS AMD EPYC9V45 and Intel Xeon6975P-C. 176660 native oracle and live homes/stack each, 6 invalid IR, 540 period,576 bigint,200 brute,3270 fallback,108 frozen,1452 collateral output,242 unchanged ELF,30 GF2. ELF1536 B 4bf140ba0d2bbd14831e71ec7665687c7add9c11108585761c84bf3176dabb4a body f6a016cb93e562446fe7a537852e62a0d7917bd978f6f851a00b3e24d423ecdf emitter90cdf2a498289b1897294069d63f16482cb29955b369157457b5e1dd62b30399 clock95bd1a6c660bc628b7e2eb745743bfaae68b4c94ddf442c5bcbc86778ba7fdc4. 88344 raw timing values independently recomputed zero discrepancies. S164 paired21 wins2 ties31 losses, native22 wins. External kernel39 wins2 ties13 losses, native/wall54/54; fivefold kernel0. Largegold paired0/6. Best external Intel largeneg4.91988x. S166 advanced after S165 completed, CI49115648417 active.

## S167 offset quotient-one normalization

Parent e6f806289915d5936d6933643da05dafe18de409. Independently verified exact S166 872 B block 9bc4636d5ac8e5f0fd816068295e8bca3f3950a7526751635a391c3ef413320a, reassembly identical. In noninitial Euclidean normalization where offset b>=m, compute b-m; if result<m then q=1, xor parity with n low bit and retain remainder; otherwise original DIV. Preserve S166 product q1 descent. Local AMD EPYC9V74, 14244 unique oracle rows across exact S166 and 3 candidates (combined q2, combined q2/q3, bq1), 56976 executions PASS; additional 4096 selected ABI+oracle PASS. 13 randomized native batch rounds discard3, local median ns S166->bq1: gold2597.850->2191.415, mixed2018.708->1640.084, stride22 33.093->30.621, neg3 20.947->19.063, short27.860->31.190, one3.513->4.162, zero3.618->3.061. Combined q2 gold2358.415 mixed1821.594; q2/q3 gold2324.032 mixed1836.686; bq1 chosen for stronger long cases despite short/one regressions. No benchmark-specific conditions. 896-byte block b41b53d9f4f697a446826d2a5092c159a6d3a7d38f6021dca00781252291afe0, local sha256sum and independent JS match. Retain S164 pinned controls and add S166 generated byte-verified controls (full ELF SHA recorded, not pre-pinned pending S166 hosted). Extra offset edge corpus. Hosted pending, no performance promotion. Stage commit while S166 active, do not advance branch until existing run completed.


## S166 exact hosted acceptance and S167 control binding

S166 source e6f806289915d5936d6933643da05dafe18de409, tree c05c2b95adc32d3e2ca4b58428de25bd6889231b, CI49115648417 2/2 SUCCESS AMD EPYC9V45 and Intel Xeon Platinum8370C. 195884 native oracle and live homes/stack each, 6 invalid IR,540 period,576 bigint,200 brute,3270 fallback,108 frozen,1452 collateral output,242 unchanged ELF,30 GF2. Exact emitter d97852b072be469398fefcf8b3e23d4708285907d02ace9cf74b7d4ed0670d5b, clock1a786560f089839bcd8bb212d3dbb7d2e7501cb4dd71afb6dbc631e8d82e71b3, ELF1544 B d353d03b7a9f14aa65b0ce1e47f214e506598ace63730dbfe379f56743e85178, body342318950499598558f5698cb8cd86470bab794718505db64ea6303e99a2d75a. 88344 raw timings independently recomputed, zero discrepancies. S164 paired kernel12 wins8 ties34 losses; native23 wins. External kernel42/54 wins; native/wall54/54. Intel largeneg three kernel fivefold profiles 6.09538x,6.00623x,5.69672x. AMD none. Correctness accepted, no general performance promotion. Before branch advance, bind all four exact S166 hashes as fixed assertions in S167's existing test, with unchanged S167 opcode and preflight. Prepared commit 100076f49a500c890061fe79edca3d63166515b8 is parent; only final corrected SHA receives CI.


## S168 direct terminal parity after product quotient-one (prepared while S167 active)

Parent 8556376c45a0bcc3eab4b735d62ecd9dd9db2e6d tree 82fa6b71dd952d86a22677ed1e68bdde5b6faa69; S167 CI49118129485. Exact S167 block896 B SHA256 b41b53d9f4f697a446826d2a5092c159a6d3a7d38f6021dca00781252291afe0. In the guarded product quotient-one branch, y>=m, y-m<m, reflected a>0. Next n=1, m'=a, b'=y-m, so floor parity contribution is floor(b'/a)&1. Directly compare remainder against a, skip if below, otherwise DIV a and xor quotient parity; jump to outer bit update. Remove redundant r11/r8/r9 state assignments and backjump. Same 896-byte size. Candidate dba2a49d9e07465763f63fc3dca3267cd2de2994f8cefe7d6377262abe249632. Constructed by 19 checked byte-edit regions from exact S167, independently recomputed SHA256 equals local sha256sum. Local AMD EPYC9V74, exact S167, reassembled control, term1/term23/term32/prodterm variants: 14244 unique oracle inputs, 85464 executions PASS. Additional 10116 terminal boundary unique rows, 20232 base/candidate executions PASS; 4096 candidate ABI+oracle PASS. Total 109792 test executions (not unique input count). Native batch 13 randomized rounds discard3, medians ns S167->prodterm: gold1947.682->1848.304, mixed1660.013->1626.563, stride22 29.070->29.038, neg3 18.557->17.491, short25.549->24.630, one3.250->3.250, zero3.146->2.953. Reassembled control gold1964.207 mixed1570.470 short24.074, so layout/timing variability limits attribution. No universal gain claim. Retain S164/S166 exact pinned control; new S167 opcode-bound control, full emitter/ELF/body/clock pins pending S167 hosted. Add terminal boundary corpus and independent candidate workflow. No runtime C dependency, no public/default/production promotion. Stage commit only while S167 CI active.


## S167 exact hosted acceptance and S168 control binding

S167 source 8556376c45a0bcc3eab4b735d62ecd9dd9db2e6d, tree82fa6b71dd952d86a22677ed1e68bdde5b6faa69, CI49118129485 2/2 SUCCESS AMD EPYC9V74 and Intel Xeon6975P-C. 243104 native oracle and live homes/stack each, 6 invalid IR,540 period,576 bigint,200 brute,3270 fallback,108 frozen,1452 collateral output,242 unchanged ELF,30 GF2. Emitter 4fb968e79627036fb1abe4087da51609adc3dd5f5b837ce357294c0142fc4d82, clock6c683c45f7e17d6f0cd50fed9619a19b135edd9b551c042369ed782a88ef53b7, ELF1568 B fffa684ba3c84b2bbd8630810af857b569e601c9149180039cba4c995cf234e8, body cd02592ee91db2663a9e1228a177d587197c6ff94e18973cfc0de17aec49f93b. 100926 raw timings independently recomputed, zero discrepancies. S164 paired kernel15 wins7 ties32 losses; S166 paired17 wins10 ties27 losses; native vs S166 1 win. External kernel51/54 wins, native/wall54/54. Fivefold0/54 all metrics. Exact remaining kernel failures scheduled n20000 AMD 4757ns vs Rust2984ns, n32749 AMD4607ns vs Rust4146ns, n20000 Intel5682ns vs Rust4686ns. Correctness accepted, performance promotion rejected. Bind four exact S167 hashes in S168 test; opcode unchanged. Prepared commit 77e9f6f0735e61b1595e0449fd5dc3b6ad1f69b3 parent; only final SHA gets CI.


## S169 bounded SSE2 wide-stride reduction (prepared while S168 active)

Parent 93c79c882279657c51ba38bebe71c1253b71e1b0, tree e490e2a73487cd7bf8af970e7ecebde2e19dafa7. S168 run49127379964 active at preparation; no duplicate CI. Exact S168 block896 B dba2a49d9e07465763f63fc3dca3267cd2de2994f8cefe7d6377262abe249632, independently verified from GitHub and local sha256sum. New candidate 1296 B SHA256 512f4316fd1f44a2a5d52add0cce12a5e786276908b6d17b02bd286d5b1d5386. Four independent two-u64 accumulators, eight elements/iteration, unsigned modular additions, scalar remainder. SSE2 baseline x86-64 only, preserve XMM0..8 (legacy SSE encodings preserve upper vector state), RBX and R8..R15 plus stack. Dispatch only 256<=n<=32768 and reduced absolute stride after removing trailing zero bits >=2^32 and popcount>=4, tested using three clear-lowest-set-bit operations without optional POPCNT. Otherwise original S168 leaf/floor path. Guard is generic cost heuristic, not a mathematical guarantee of superiority; small reduced stride and sparse patterns avoid observed extreme regressions. No AVX execution in new emitter. Local Intel Xeon Platinum8573C actual test-only AVX2/AVX512/guarded prototypes and base:1188 inputs,4752 executions PASS. CPUID/XGETBV/CPUID7 every call was ~27-32us guarded total; rejected. Eight SSE2 variants + base 1986 rows,17874 executions PASS; reduced-stride guard trial 5986 rows across3 implementations17958 PASS; sparse guard trial5986 rows across3 implementations17958 PASS; final candidate4096 ABI checks PASS (9 GP,9 XMM,two stack canaries), local wrapper compiled and executed. Total local counted separately: 4752+17874+17958+17958+4096=62638 test executions, overlapping inputs not unique. Local measured on single pinned virtual Intel core, randomized 11 rounds discard3, x changes per call, median batch ns S168->sparse: n256 4090.93->28.87;1024 5506.35->104.94;4096 5576.46->819.18;8192 9604.67->1920.45;16384 8346.16->2375.19;20000 9365.04->3568.36;32749 7941.12->4975.71;65536 8087.95->8607.61; n127 21.91->23.11. Random strides per length, not frozen corpus or external comparisons; substantial timing variation on host. Structured n20000 3<<60 5.58->6.75, (1<<62)+3 414.34->396.11, (1<<32)+1 239.49->254.89,22 539.32->677.93, -3 329.99->329.11; golden stride7674.79->3591.19. Unguarded sparse-path regressions observed, guard mitigates but does not eliminate all regressions. No promotion. Test harness retains all previous rows and exact S164/S166/S167 controls, S168 opcode-bound control (full pins pending S168), adds vector guard and tail rows, actual emitted-block ABI plus independent oracle. Runtime remains STC, C only Stage0 and existing test launcher, Python and assembly test-only. Candidate staged while prior CI active; do not advance branch until prior complete.


## S168 exact hosted acceptance and S169 control binding

S168 source 93c79c882279657c51ba38bebe71c1253b71e1b0 tree e490e2a73487cd7bf8af970e7ecebde2e19dafa7, CI49127379964 GCC/Clang 2/2 SUCCESS (GCC Intel Xeon Platinum 8573C; Clang AMD EPYC 7763). Each job 126772 distinct corpus rows, 126772 oracle and 126772 live homes/stack checks; total across jobs 253544 each, not distinct inputs across jobs. 6 invalid IR,540 period,576 bigint,200 brute,3270 fallback,108 frozen,1452 collateral output,242 unchanged ELF,30 GF2. Exact emitter aecaa6d92fbb8c1acfad4ca59a690e083d77239195506fb00c1e9a6561dbe68d, clock be11c1ad12039779313147b0a20421e856bdacb74d5c60178bf769bf0030c7eb, ELF1568 B 1de5881dc41c44c04b5ad4b2d7e0fbcba91ed49b3061fe686e51335d238855d7, body 663c629963bdf69f6f37914f8ae0967db55e014732c1432b701573f0e98eb130. 113238 raw timing samples independently recomputed (median/P95/P99/MAD), zero discrepancies. External kernel wins 36/54, native/process 54/54 each; fivefold 0/54 each. Intel scheduled n20000 7501ns vs Rust6721ns; n32749 7173ns vs Rust10918ns. AMD scheduled n20000 5611ns vs G++7083ns; n32749 5401ns vs GCC11341ns. Runner CPUs differ from S167; no cross-host speedup claim. Correctness accepted; performance promotion rejected. Native single executable driver remains NOT_RUN. Four exact S168 hashes bound to S169 harness, no candidate emitter edits. Prepared S169 parent dd26c5c1b35cb5ba4ba2427d66476f12dd4d06b0 retained; final binding commit alone should get CI.


## S170 independent SIMD geometry probe (prepared while S169 active; test only)

Parent f6173431daec4551c64e8983fbc3611f723663c5 tree 16cfbb88df16688c7608ba9740878317f0d19df6; S169 CI49150308504 IN_PROGRESS at staging. No branch advance or workflow for S170. Exact S169 opcode 1296 B 512f4316fd1f44a2a5d52add0cce12a5e786276908b6d17b02bd286d5b1d5386 decoded and independently SHA256 checked. Local Intel Xeon Platinum8573C, pinned CPU, test-only assembly replace vector suffix after offset 0x3cb, preserve scalar/floor fallback. Five SSE2 variants and exact control on 2500 rows 15000 oracle executions PASS; no universally better variant. Four wide variants + control same deterministic 2500 rows 12500 oracle executions PASS (not 2500 extra distinct inputs relative to SSE2 run). 1024 ABI inputs x4 variants=4096 PASS: full ZMM0..15, nine GP live homes, frame and two canaries. Wide probe requires OS-enabled AVX2 and AVX512F via one process-level check before any prototype execution; even AVX2 variant saves full ZMM on this AVX512 test host. No runtime ISA dispatch or public STC emitter change; production NO-GO. Local batch ns medians, 11 randomized rounds discard3, 1000 calls each, stride golden ratio constant and changing x, columns S169/AVX2x4/AVX512x4/x6/x7: n256 31.96/57.17/38.14/46.45/53.99; n1024 122.10/113.91/71.65/78.25/81.68; n4096 514.70/287.54/248.55/206.82/232.29; n8192 1055.98/554.43/431.05/406.22/488.38; n16384 2200.72/1140.74/851.97/883.11/862.69; n20000 2705.40/1393.89/1247.41/947.28/930.43; n32749 4714.93/2179.38/1555.93/1602.25/1787.29. Local variant byte pins in s170_simd_probe.py; generator and independent C oracle/ABI harness preserved for reproduction, combined repository entrypoint not yet run. No frozen or independent rival performance acceptance. Small-n regression and process-level safe dispatch integration remain open. Do not execute prototype on unsupported CPUs; do not publish these experimental bytes in a runtime emitter.


## S169 exact hosted acceptance; S170 native feature gate and reproducible probe

S169 source f6173431daec4551c64e8983fbc3611f723663c5 tree16cfbb88df16688c7608ba9740878317f0d19df6 CI49150308504 2/2 SUCCESS. Both jobs Intel Xeon6975P-C; no new AMD evidence. Each 132756 distinct corpus rows, 132756 oracle and live homes/stack each, 4096 additional SSE2 ABI and oracle; total across jobs 265512 primary oracle and ABI each, 8192 extra ABI and oracle; repeated inputs not unique. 6 invalid IR,540 period,576 bigint,200 brute,3270 fallback,108 frozen,1452 collateral output,242 unchanged ELF,30 GF2. Emitter f51cfa4706992f9678724de92805b18ef2f5d46ab594c0b459a5d825517c99a8, clock dc926ac4cc084d8f9040f9feb81324e0ea289ba61ed18421acf3ae16dcba47d2, ELF1968 B cc3fe9c9aaf088cfaab5572dbbb7fd86684ee9db913f5e2a3c90a5f23dd6d10f, body 659f9cc9593a03499ca5d5ba985010b45fc80ae478629648a9369a670e152240. 125820 raw timings independently recomputed, zero median/P95/P99/MAD or goal discrepancies. Kernel40 wins1 tie13 losses, native/wall54/54 wins, fivefold0/54 each. S168 paired6 wins48 losses. Clang runner scheduled n20000 1984ns vs Rust4668ns, n32749 3089ns vs Rust7439ns; GCC runner2015vs4719 and3135vs7612ns. Correctness accepted, performance promotion rejected. S170 test-only exact base1296 B and four wide variants1392/1496/1616/1680 B reproduced all four pins independently. Native baseline-ISA CPUID/XGETBV gate with leaf, XSAVE/OSXSAVE/AVX and XCR0 checks, no XGETBV on rejected leaf1. Local Intel Xeon Platinum8573C GCC and Clang: each 73728 synthetic policy rows, three native feature comparisons, forced baseline2500 oracle +2500 dispatch, wide12500 oracle +2500 dispatch,4096 ZMM/GP/stack ABI. Totals 147456 synthetic policy executions (73728 distinct rows),6 native comparisons,30000 direct oracle,10000 dispatch oracle,8192 ABI; overlapping rows, not unique total. Fixed signedness warnings found by -Werror. Immutable process-scope feature result read once on pinned core, forced baseline disables all wide entrypoints, wide requires both AVX2 and AVX512F because even AVX2 prototype preserves full ZMM. Candidate selected only 1024<=n<=32768, still subject to internal stride guard; no production ABI or STC emitter changes. Native no-AVX hardware path not physically exercised; forced fallback is not equivalent to a different CPU. Local batch medians ns (S169 / best wide; not frozen): GCC n20000 2498.69/912.13, n32749 3895.47/1474.70; Clang n20000 3657.72/1002.13, n32749 4229.16/1534.38. 560 new raw batch timings; small n256 regresses. New two-job probe-only workflow, no duplicate S169 CI. Hosted probe may report explicit ISA SKIP after mandatory baseline test; no false wide PASS. No runtime optional-ISA acceptance, production NO-GO.


## S170 hosted probe acceptance; S171 compact direct exits

S170 source b1a967e51308b05132cddd90a5189a477fdb2ad9 tree b269e5e58e92351d0bc3c3602675d9e1a60dbc1f CI49156575935 2/2 SUCCESS, AMD EPYC9V45 GCC and Intel Xeon6975P-C Clang. Four exact block pins each, total147456 synthetic gate executions,6 native feature comparisons,30000 direct oracle,10000 dispatch oracle,8192 ABI,560 raw batch timings; both masks3 and actual wide paths exercised, forced fallback selected_wide0 on both. Repeated corpus rows not new unique inputs. AMD S169/best wide medians n20000 2053.5315/326.031ns, n32749 2966.096/533.881ns; Intel1736.731/666.2875 and2872.9655/1088.342ns; test-only batch, no external frozen performance acceptance. No native no-AVX physical evidence. S171 exact S169 block1296B ->1296B compact candidate 0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547. Reassembled first 174 bytes with shorter signed magnitude normalization (NEG+CMOVS, INT64_MIN unchanged), direct closed-form exit; short n<256 jumps directly past repeated comparison, rejected large vector guards unconditionally enter floor fallback, final restored path directly exits. Rest of arithmetic and SSE2 unchanged. Local Intel Xeon Platinum8573C first four candidates+control18000 rows90000 scalar oracle executions PASS; second run three retained alternatives+compact+control same deterministic18000 rows90000 PASS (not new rows); compact8192 full-u64 bigint oracle and8192 ABI PASS. Two runs each3150 raw batch timings; compact in second run 77 wins/8 within +/-3% band/5 losses across90 profiles using explicit speed ratio tolerance; median ratio1.16137. Wide stride medians base->compact n12728.13->25.27ns,n25639.73->33.55,n1024117.19->128.33,n200003929.77->3171.85,n327495976.23->5747.67; timing variation, no universal claim. Three new STC emitters, full S169 corpus plus signed/exit edges, exact S169 four hashes and historical controls. Local native opcode test not full self-hosted ELF; hosted pending. No optional ISA integration, no production promotion.


## S171 hosted correctness evidence and launcher capacity repair

S171 source 19151218b0695de8aa84ee91a54f46c9c7a8fba3 tree 4c5a78802d7cea6494df66bc1589ffd67becd648 CI49157962234 0/2 FAILURE (GCC AMD EPYC9V74, Clang Intel Xeon6975P-C). Both jobs reached 134646 oracle and 134646 live homes/stack each, 4096 extra oracle/ABI each, 270 period, 288 bigint,100 brute,1635 fallback,54 frozen checks,726 collateral output,121 unchanged ELF,15 GF2 per runner. Exact emitter9602c95a72f2590c792d6b5eac3877368ed470dad17f0138640a59f71b59aa31 clock12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f ELF1968 B 3cccde623322456c59e5fa132fdb885e2c90c0e0e14895c827106cba1429238f body bb032f617b7bb85ade5485541476d096bef07fa266da0317dea6ae7d3a6becce. Failure at first native process benchmark: 11 programs (candidate+5 STC controls+5 rivals) exceed original launcher maximum10. Source-level argument limit verified; hosted logs report nonzero exit, no valid full score. Preserve old launcher and failed CI; scoped launch_s171.c raises capacity to16, no timing boundary/round count/shuffle/output contract changes. New preflight GCC+Clang each 3939 valid timing rows (2,10,11,16 programs, all 101 samples and exact deterministic order),3 invalid capacity rejections and2 child failure cases. Local total7878 rows; no performance claim from synthetic /bin/true. No emitter edits; fresh hosted rerun required. Production NO-GO.


## S172 experimental frame-local lazy feature cache (not a runtime emitter)

Parent 2fd224495953d283d1174a331dbd96713fc4135b tree c7902e83dacea873d3b2206ae9df752404d6754e; S171 capacity repair CI49159055022 queued. No branch advance while active. Exact S171 block1296 B SHA256 0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547, append test-only native gate and S170 w8l4 geometry, four exact rel32 patches; 1936 B SHA256 2f688a581eee37d1d3c80788fc31dc8e10069139ab3662f091b5ef4a365af691. Caller owns 544-byte frame, dword [rbp-536] states 0 unknown,1 SSE2-only,2 AVX512-ready, all other values fallback; optional ISA only after checked leaf1 XSAVE/OSXSAVE/AVX, XGETBV mask0xe6, leaf7 AVX2+AVX512F. Only eligible n>=1024 and existing stride guard reaches gate; smaller/closed form/large fallback don't detect. Single pinned CPU affinity must remain immutable throughout cache lifetime; no production migration/hotplug claim. No W+X, no global cache. Local Intel Xeon Platinum8573C GCC+Clang each 4000 deterministic rows, 20000 oracle assertions (two single calls and three batch comparisons, batches three kernel calls each), five cache-state assertions,8192 full ZMM0..31/GP/frame ABI assertions. Total40000 oracle assertions,10 state assertions,16384 ABI,384 raw batch timings; duplicate rows across builds, not new unique cases. GCC median ns base/warm cached/forced SSE2/cold each: n127 25.421/25.754/25.746/26.75;256 31.87/31.892/31.911/32.49;1024 118.286/104.099/117.68/38322.18;4096 485.905/233.504/509.918/37941.63;20000 2373.455/994.8/2610.801/38430.95;32749 4032.352/1531.084/3997.686/39841.68. Clang n20000 2379.265/956.889/2377.349/37115.47;32749 4074.867/1538.802/4041.573/38575.14. Warm includes first detection once per 1000-call batch; cold resets cache every call, 50 calls per batch. No frozen performance comparisons. Cold cost rejects unconditional single-shot runtime integration. Existing normal main frame512 and clock frame528; prospective cache slot must be separately allocated and initialized only when admitted op50 exists, all offsets and collateral ELF preservation need whole-emitter acceptance. This is a probe only; combined repository Python entrypoint not yet run, no hosted S172 workflow dispatched. No runtime dependency/promotion.


## S172 local combined entrypoint and S173 work-budget probe

S172 exact source 9e29bb24f1dd254b246d62207a8ad328ac14f948 tree 2add916d512cbcc773dedb1ad8eb57b9b594dbac: combined entrypoint reproduced locally with GCC and Clang using hash-bound opcode excerpts instead of full checkout. Four S172 source blobs (generator, C, wrapper, ABI) independently match repository; local S170 helper reconstructed, not exact full source. Both reproduce 1936-byte pin and report 20000 oracle assertions,5 cache state checks,8192 ABI each; repeats of prior corpus, not new distinct rows. S173 starts from exact S172 generator and replaces gate only: eligible work accumulator in owned dword [rbp-536], threshold1048576 elements, 0x80000001 deny and 0x80000002 allow, other out-of-range states fallback. No CPUID below threshold, detection once on crossing, same guard and fallback, no ISA or frame changes in actual STC emitters. 1976 B SHA256 664429179b7931570073764ccfe3d90c2bef9a2fed8ce788e95dde4530ddba89. Local combined entrypoint with pinned opcode excerpts, Intel Xeon Platinum8573C, GCC and Clang each42000 oracle assertions,1750 state transitions,16384 ZMM0..31/GP/frame ABI assertions (unknown/deny/threshold-crossing/allow),735 raw timing batches. Total final runs84000+3500+32768=120268 assertions,1470 timing batches,6000 main deterministic rows and 250 tested n thresholds per build, repeated across builds; preliminary runs not additionally counted. Feature mask3 both, no unsupported physical host. S173 gate still relies on trusted initialized caller frame and pinned CPU; explicit allow state is a test fixture only. Local GCC median per-call ns S171/S173, including detection and initialization across all batches: n20000 calls1 2487.649/2566.263,64 2436.197/2798.268,128 2446.492/1879.767,512 2398.225/1162.163,1000 2441.961/1032.624; n32749 calls1 4143.678/4020.582,64 4177.777/3462.698,512 4218.336/1676.621,1000 4042.542/1639.972. Clang n20000 calls64 2396.637/2772.168,1000 2467.703/1025.899; n32749 calls64 4011.019/3382.445,1000 4068.597/1742.434. Single small overhead and threshold-crossing cost remain; not universal, no production promotion. 1M threshold chosen as experimental fixed budget, not tuned to frozen external rivals. S172+S173 hosted workflow prepared with per-job raw logs and manifest. No rerun while S171 repair CI49159055022 active; no main edits. No runtime AVX512 or 5x external acceptance.


## S171 repaired full acceptance and S174 rejected prefix trials

S171 exact repaired source2fd224495953d283d1174a331dbd96713fc4135b treec7902e83dacea873d3b2206ae9df752404d6754e CI49159055022 2/2 SUCCESS (GCC AMD EPYC7763, Clang AMD EPYC9V74). Each134646 main oracle and live homes/stack,4096 extra SSE2 ABI and oracle,3939 launcher timing rows. Totals269292 each main,8192 extra each,7878 launcher rows; repeated input corpus, not new unique rows. Exact emitter, clock, ELF and body unchanged from failed launcher-only run. Raw independent audit138402,0 median/P95/P99/MAD mismatches,0 fastest/ratio/5x mismatches. Kernel50 wins4 ties0 losses; process/native54 wins each; fivefold0/54 each. S169 paired28 wins21 ties5 losses. S168 paired11 wins20 ties23 losses. GCC scheduled n20000 STC2023ns vs GCC6633, Clang9387, G++6633, Clang++9347,Rust8155; n32749 STC3016 vs GCC10560,Clang14267,G++10569,Clang++14206,Rust13004. Clang runner scheduled n20000 STC1743ns vs Rust2814, n32749 STC2624 vs Rust4227. No new Intel evidence. Correctness accepted, no general fivefold promotion. S172+S173 fast-forward to 6bfe45e743dab907b88195ceeb9bea09a82d8a80 exact tree e54b8216d99be978759f6e97b56c8c41a5f5e24d, CI49160303957 in_progress, no duplicate runs.

S174: three mathematically equivalent power-of-two range prefix pair reductions, plus appended n=2 direct path. Exact S171 control1296 B. paira1296 B a026df9f061cb4db4f142b1d02242e0c4b7e7608f3816fcfdc36bab4622e663f, pairb1296 B 465c0c54fdee4ed02d35dd3074241953e5dfbfa456339d9d133be2301cf3c499, pairtwo1296 B 0edf4d74d8cce3c7e8c26c90aebbea6b68162d561b922b784b6c91f71c562796, direct1320 B 6f398de5286e3fe10e17ff1c952b1cc79b76869a15448ca9df8bfa71a5e8f954. First fixed-size direct attempt failed assembly (.org backwards), not executed; appended direct succeeds, leaves general instructions at original offsets except exit rel32. Local Intel Xeon Platinum8573C pinned CPU GCC/Clang each64000 pair oracle and32000 direct oracle assertions, total192000; reused 16000 deterministic rows. Independent bigint floor-sum oracle 2048 distinct full-u64 rows x5=10240 PASS, total202240 assertions; 9408 raw batch timing samples (two builds each3136 pair and1568 direct). Local ratios across112 profiles, +/-3% band: GCC paira61/16/35 median1.08757, pairb51/29/32 median1.00265,pairtwo31/10/71 median0.91290,direct41/37/34 median1.0; Clang paira13/32/67 median0.87757,pairb9/21/82 median0.85818,pairtwo13/6/93 median0.72052,direct22/26/64 median0.91926. Direct n2 wide stride GCC5.532->2.342ns,Clang7.681->3.006ns, but broad regressions. No promotion, no new STC emitter, no new native ABI acceptance. Reproduction harness consolidates separately executed local source fragments; combined repository entrypoint pending; no hosted S174 dispatch. Preserve all results, do not count these as frozen competitor measurements. Production NO-GO.


## S175 experimental STC affinity-scoped emitter integration

S172/S173 CI49160303957 2/2 SUCCESS exact6bfe45e743dab907b88195ceeb9bea09a82d8a80. Intel8573C and AMD9V45 each S172 20000 oracle,5 states,8192 ABI,192 raw; S173 42000 oracle,1750 states,16384 ABI,735 raw. Total124000 oracle,3510 state,49152 ABI,1854 raw; same prior deterministic corpus repeated, not new unique rows. AMD n32749 1000 calls3427.2915/846.237ns; Intel3586.7945/1457.7555ns. S175 exact opcode2088B dcf93966733b1fa78c6fc3381a45b07d58620dc8c7b5585aa03e2f644ac027be, S173 budget policy plus Linux sched_getaffinity syscall at threshold, bounded128B mask, exactly one bit required, all error/empty/multiple/oversize masks deny. No process affinity changes by runtime. Assumes external affinity and CPU feature set remain stable for entire frame lifetime; hotplug/externally changed affinity NOT_ACCEPTED, no general safety promotion. Separate experimental regular/pipe/clock emitters, conditional main frame544B and initialized dword[rbp-536] only if op50 present; no op50 no frame/ELF change. New op50 size2088, main offsets adjusted16B. Local Intel8573C GCC and Clang each42000 oracle,1750 states,16384 full ABI; multi-affinity5 CPU each1000 checks; total122268 assertions,1470 raw, repeated corpus per compiler. GCC n32749 calls1000 base4123.194/candidate1607.334ns; Clang4160.054/1808.020ns. Cold/threshold overhead remains, GCC n32749 calls1 5807.032/7549.658ns. Test wrapper evidence only; full STC native rebuild, actual repeat-loop ELF and frozen comparison pending hosted. S174 rejected source retained, combined reproduction pending. No default change; production NO-GO.


## S176 vector quotient/reduction alternatives and real syscall denial

S175 exact parent 46899c4113ee1009e5b1761a4582ce67a58ffff3 tree 159fa7e3a1de812bf38ac4cf5b5d8a44bb6cd61e; CI49162477009 in_progress at preparation. S176 preserves complete S175 gate up to0x625 and regenerates only vector geometry using exact S170 w8l4 assembly. Control2088B dcf93966733b1fa78c6fc3381a45b07d58620dc8c7b5585aa03e2f644ac027be; shift2080B d910cb2ee8ceb65ad0c2e39e68f9f171fa643ba2248e2d998619ad09dbeb63d4; reduce2048B 66c41b215aa36361990c62411fe9668d46debb4e96cc2e9ef9d1e8518fe547e1; both2040B 5c73cccf6b9392f243557128505709475a34c4663a1371c4d34b61444cd76dd2. Exact local independent reassembly4/4 pins matches original. Local GCC/Clang on Intel Xeon Platinum8573C pinned CPU mask3: each98304 oracle assertions across8192 deterministic rows, four variants and three states (deny, threshold crossing, trusted allow); each49152 ABI assertions across three variants, four states,4096 rows. Total196608 oracle,98304 full-register/frame ABI; 2912 raw warm-wrapper timing rows. An initial GCC misleading-indentation warning fixed before execution. All52 profiles relative S175: GCC shift14 wins30 near8 losses median1.00384; reduce22/21/9 median1.00976; both19/22/11 median1.01428. Clang shift7/32/13 median0.99987; reduce16/24/12 median1.00269; both19/23/10 median1.00705. Wins ratio>1.03, losses ratio<1/1.03. GCC both n1024 wide70.501->67.719ns,n32749 1530.354->1501.579; Clang70.141->67.750 and1544.671->1533.899. No performance promotion; code-size gain48B not sufficient, long n20000 regressions observed. Real Linux seccomp BPF in separate forked child injects EPERM/ENOSYS/EINVAL only for sched_getaffinity; direct syscall errno verified, then threshold transition, oracle, below-threshold state, repeated fallback; GCC+Clang each3000 assertions, total6000 PASS. No changes to parent process policy, no unsupported-hardware or dynamic-affinity proof. Total300912 scoped oracle/ABI/fail-closed assertions; repeated deterministic rows not unique. Combined source entrypoint prepared, not yet run as a whole. No STC runtime emitter change; no hosted S176 dispatch while S175 active; production NO-GO.


## S175 full hosted evidence and S177 selective emitter admission

Exact S175 source46899c4113ee1009e5b1761a4582ce67a58ffff3 tree159fa7e3a1de812bf38ac4cf5b5d8a44bb6cd61e CI49162477009 2/2 SUCCESS (both Intel Xeon6975P-C). Each134646 main oracle/live homes/stack,4096 SSE2 ABI+oracle,42000 wide oracle,1750 state,16384 wide ABI,1000 multi CPU fallback,35 repeated ELF fixed affinity and35 multi. Exact emitter117836bffcabdbd1ecae6eeb22804e8b82f3a0f5e273060b97ae9e246da80217 clockbcb4ca559df71674c0ff0aeda0ac5f9c8ff544c23ec0966d1e0e1131a39db253 ELF2776B97d3d436de1ecc75590717eac41131b6e58e4d84f41639b6df7a47f113472c94 body3b7801bc503c7bd4d19d82192fbcba8d815563c2388dcd4cb0322b01bda18085. Repeat ELF247a922f6ff305ccff94c2a902747a976bf90aa594f3a62fa23515fc13f30eb1, S171 control a793219ee8e36fe321a9bc9c145559d669a17d83cbbc960c46d825d9c0038544. Independent raw audit150984,0 stat/goal mismatches. Kernel53 wins1 loss0 ties, fivefold0/54, native process54 wins16/54 fivefold, Python subprocess54 wins0/54 fivefold. S171 paired34 wins2 ties18 losses. GCC scheduled20000 S1752031ns/S1711995ns/Rust4686ns,32749 S1753130/S1713107/Rust7453. Clang scheduled20000 S1752016/S1711989/Rust4682,32749 S1753133/S1713107/Rust7445. Single-shot no amortization; regression despite correctness. S177 source derived from S175 and exact S171 opcode, no arithmetic changes. Validated main IR only: select wide mode when >=32 static op50 sites or backward conditional/unconditional edge crosses an earlier op50. Otherwise exactly S171 layout and opcode; wide case adds792B/site before optimization and16B frame/init as S175. 32*32768=1048576 threshold; conservative false positives allowed, no false negatives relative finite CFG necessity. Local Python independent reachability model30012 cases (10000 exhaustive four-site abstract CFGs,20000 random,12 directed),19819 selected,16511 required,3308 conservative extra,0 false negatives. Model source SHA256 19745296e918d7bc7242c7c2122f9f4a3e53babd38b2819a5ac051ed7386cb7a. Abstract graph tests not native execution. Hosted workflow prepared: full native rebuild, exact straight-line and noncrossing loop equality to S171, 31/32 static boundary and repeated loop equality to S175, real clocked repeated ELF against S171 distinct from frozen workloads, prior frozen and GF2 acceptance preserved. No dynamic affinity/hotplug safety claim, no promotion until actual hosted results. S176 prepared parent retained; no new local machine code executions asserted in this slice. Production NO-GO.


## S177 fixture repair, S176 hosted completion

S176 exact source9c6e7466ff32ede4bf726f3a2f96515bef692036 treeaaa2fd695e7353320dc7798783c8fa53389d3adb run49271512710 SUCCESS 2/2 (GCC Intel Xeon6975P-C, Clang AMD EPYC9V45). Both 98304 oracle,49152 ABI and3000 seccomp assertions,1456 raw timing rows, all four opcode pins. Total300912 hosted assertions,2912 warm-wrapper timings. Repeat of local deterministic corpus, not distinct rows. No emitter variant promoted. S177 run49271513076 FAILURE 0/2: both native self-host rebuilds, opcode pins,30012 CFG model cases,4096 SSE2 ABI/oracle,35 fixed and35 multi repeat ELF cases, and 21 straight-line boundary cases preceding line563 passed (no dedicated boundary marker in failed run). Stopped at new noncrossing fixture: declaration op7 after output op9, violating the accepted emitter declaration prefix. Source inspection shows op9 clears prefix and op7 rejects prefix!=1. Local independent subset-validator/interpreter reproduces reject at instruction6, corrected fixture accepts and returns [3,5] in60 steps. Not actual native execution. Repair moves declaration to beginning without changing any emitter or opcode. Adds explicit reject assertions against S171/S175/S177 for original malformed input and exact S171 output/layout for corrected input, explicit static boundary marker and status/count diagnostics. Full native acceptance and repeated timing still pending. No new frozen scores from failed run. Production NO-GO.


## S178 portable SSE2 geometry experiments

S177 repair parent 3161eb059c7536dce5827ea766fa8f65505f3415, tree 916f7aa777b213f90954ad7646cedd2090673470, CI49273093443 in_progress. Independent S178 native probes derive exact S171 1296B block (SHA256 0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547), preserve prefix and all scalar paths except exit relocations. u2 4 lanes unroll2 1336B 023a8d9654346652403526d59dbec9f1939e223cced5521b2c9b4cbc38e1294f; u4 4 lanes unroll4 1416B 78750d41fca37f2e7351bbdabc08818c3ad059a3c8bd383c08db739a66ac328d; l6 6 lanes 1456B 2b75f3c4517f8ac8ac303517ad7ec7c891c31dada6f686c7490bb8314d9afdd7; l7 7 lanes 1528B 716bd131e185b924d67f3d611bec158fb662eead608adb849573ca4553f080b7. No CPUID or optional ISA. Local AMD EPYC9V74 CPU0: GCC+Clang each60000 scalar oracle and60000 full XMM0..15/GP/stack ABI assertions (12000 deterministic rows per build x5 variants); independent bigint floor sum 2048 full-u64 rows x5, 10240 oracle+10240 ABI. Total260480 assertions,3360 raw timing batches. Repeated rows across compiler builds not distinct cases. GCC u2 11/29/8 median1.00183, u4 14/27/7 median0.99957, l6 8/34/6 median0.99989, l7 11/29/8 median1.00180; Clang u2 10/37/1 median1.00765, u4 9/32/7 median1.00726, l6 9/29/10 median1.00478, l7 5/38/5 median1.00265 (48 profiles each; +/-3% ratio band). GCC n20000 wide S1711447.316/l6 1395.028ns, n32749 2351.275/2328.732; Clang n20000 1421.337/u2 1383.411, n32749 2367.369/l6 2269.324. No performance promotion. Combined repository entrypoint reconstructs separately run generator, C harness and full-u64 checks; combined entrypoint not yet run. No frozen competitor claim. S176 independent raw audit all52 profiles/7 samples per variant on each runner, GCC shift2/49/1,reduce14/35/3,both9/39/4; Clang shift4/46/2,reduce11/32/9,both6/38/8. No S176 promotion. No new branch push or hosted run while S177 repair active. Production NO-GO.


## S179 independent closed-form, clock and floor-sum lanes; S177 timing repair

S177 repair run49273093443 0/2 FAILURE, both exact source3161eb059c7536dce5827ea766fa8f65505f3415: 22 selective cases each,31/32 boundary exact, late declaration rejects3 each,35 fixed+35 multi repeat each,134646 oracle/live homes stack each,121 collateral ELF unchanged,15 GF2 each. New emitter8fd967816c665203ed50e04425d9e93dd8ff298927cc83e59c42f988a5935e1a, single-shot ELF1968B exact S171. Both fail TypeError Random has no len at split_ir: repeat IR rr overwritten by reflection RNG at line666. Rename repeated_ir and reflection_rng, type guard; no emitter change. Old frozen results unchanged. S179 local AMD EPYC9V74 pinned CPU0 exact S171 base, replace only bytes0x58..0x9e in power2 closed form with exclusive-prefix identity F(t)=((t-1) if odd else 0) XOR ((t>>1)&1), where F(t)=XOR [0,t). Three alternatives branch49B,cmov57B,parity53B padded to original length1296, SHA256 pins in probe. GCC and Clang each64000 oracle and64000 ABI; independent bigint2048 rows x4=8192 oracle+8192 ABI once. Total272384 assertions,4480 raw timed batches. 80 profiles per compiler; GCC branch7/16/57 median0.89855,cmov7/21/52 median0.91652,parity8/17/55 median0.90882; Clang25/28/27 median0.99958,32/22/26 median1.00046,17/30/33 median0.99955 (+/-3%). No promotion. Empty clock pair diagnostic10000 raw syscall+10000 libc/vDSO samples per compiler; medians90/20ns both, P95 GCC91/30 Clang100/30, P99 110/31 both. Local hardware only; no subtraction from frozen scores. Floor-sum C oracle prototypes plain/reflected/initial mask normalized (reflection identity also explored historically S155), not runtime code: GCC and Clang each16384 independent bigint oracle assertions, total32768; 20 profiles/compiler x4 x7=1120 Python-FFI batch timing samples incl overhead, not comparable to frozen. Median ratio plain over mask GCC1.2793 Clang1.2593; native S171 over mask0.79755/0.73857, reject. Combined local272384+32768=305152 scoped assertions,5600 kernel batch/FFI samples and40000 clock samples, deterministic reuse not unique. Repository entrypoint derived from locally executed separate components, combined entrypoint pending hosted. New six-job independent probe workflow (S178/S179 closed/floor x GCC/Clang), separate S177 two-job repair, same exact revision, no duplicate. S175 prior 54 profiles cover nine XOR families only; 130 classical fixture families and frozen GF2 broader full fivefold gate remain open. Baseline measurement diagnosis does not alter frozen workload or score. Production NO-GO.


## S180 matched call-boundary diagnostics, dynamic independent lanes

S178/S179 hosted run49279498043 SUCCESS6/6 exact96eaf2463173809c510a39d6108b72775144330c. S178 GCC Intel6975P-C and Clang AMD9V74 each60000 oracle+60000 ABI+10240 full oracle+10240 full ABI (280960 total),3360 raw timings. S179 closed AMD7763 both each64000 brute+64000 ABI+8192 full oracle+8192 ABI (288768 total),4480 raw kernel timings; 10000 raw syscall and10000 libc clock samples each, syscall medians400/381ns, libc30/30ns. Floor Intel8573C/AMD7763 each16384 oracle (32768 total),1120 FFI raw samples. Combined602496 scoped hosted assertions; 8960 kernel/FFI batches,40000 clock samples. These reuse deterministic corpus and are not frozen comparisons. S178 S179 variants no general promotion. S177 run49279498022 active at preparation. S180 separate diagnostic only: exact historical S171 opcode and unchanged V110 reference kernel code via C inclusion or Rust appended ABI adapter, same eight-u64 dynamic library call boundary. Nine fixed XOR families, each six final records generated with identical seed and prior draw consumption; three historical timed positions (3/4/5), syscall/libc clock, batches1/64/512,17 retained randomized-order samples, noop observed separately without subtraction. Independent bigint oracle, raw output and source/library provenance. Local smoke on AMD9V74 exact S171 opcode plus two simple independent C brute references (NOT actual five frozen rivals), GCC and Clang harness each18 oracle and1224 raw samples, total36+2448. Full hosted wrappers and frozen reference adapters not yet executed. 18 distinct matrix jobs, max-parallel9, refill free worker slots, independent of previous exact S177 run. No overwrite of existing benchmark or runtime, no 5x acceptance inferred. Coverage still only nine XOR families; remaining V110/V117 classical and GF2 require independent work. Production NO-GO.

S180 preflight correction: Rust adapter passes compile-time CASE literal to the unmodified reference kernel, avoiding adapter parse overhead. Correct hosted S179 closed full-u64 totals count both actual executions, not local one-time full test. No benchmark ran on this correction yet.


## S177 and S180 acceptance; S181–S183 independent candidates

S177 run49279498022 exact96eaf2463173809c510a39d6108b72775144330c 2/2 SUCCESS, AMD7763 and AMD9V74. Selective emitter 8fd967816c665203ed50e04425d9e93dd8ff298927cc83e59c42f988a5935e1a; clock6d3198eecb304bd150be81a222dbd2622c9da3654efdb2de4020daf1175b6d7f. Single-shot ELF/body exact S171, each134646 main oracle and same live homes/stack count, 4096 SSE2 ABI/oracle, 22 selective checks,35 fixed+35 multi repeat,121 collateral and15 GF2, no collateral byte change. Independent raw score audit153216 samples including2232 repeated timings, zero discrepancies. Frozen kernel47 wins5 ties2 losses, zero5x; process54 wins and native process54 wins, zero5x each. Repeat AMD9V74 n32749 calls1000 2284.362/1314.096ns (1.738x), AMD7763 2643.588/2603.423ns (1.015x). No performance promotion. S180 run49280657785 exact803803e7b12ef0a6f136903b5ec70c86ac0629ae 18/18 SUCCESS,648 oracle checks,38556 raw measurements,324 mode/profile records, independent recompute zero discrepancies. Matched-call diagnostic libc512:24 wins1 tie29 losses,12/54 fivefold, median0.98255; best largeneg Intel6975P-C n1048576 9.9765625 vs Clang899.0390625ns (90.115x); worst scheduled_pow2 n127 3.173828125 vs Clang2.6328125ns. Noop1.0957–3.1895ns/call, syscall batch1 noop149–551ns. Different measurement boundaries, no replacement of frozen acceptance. Six completed S178/S179 jobs, two S177 jobs, eighteen S180 jobs total26 completed; no duplicate CI. 
S181 reference-only period math: full period of normalized odd stride has XOR zero for width>=2 (bit0 handled separately), complement interval if shorter, optional reversal; 7680 rows x5 x2=76800 oracle,2450 FFI-inclusive raw samples. General median ratios below1, but UINT64_MAX wide stride GCC11771->751.5ns and Clang12220.2->749.5ns. Native candidate odd1352B, period1368B, bounded1384B, exact pins in s181_native_probe.py. First separate 3-way run11210 rows x3 x2 compilers x2 checks=134520,2772 raw. Subsequent 4-way run11210 x4 x2 x2=179360,3696 raw; deterministic corpus reused, not new unique rows. Bounded only enters gate on n>32768 and checks n>=2^30, avoids changing shorter floor path bytes; targeted native UINT64_MAX GCC10694.9->512.0ns, Clang11863.2->515.7ns, FFI included. Mixed regression across66 profiles; no default change. S182 three exact-size patches (zero-first prefix, positive magnitude mask reuse, both); 12074 x4 x2 compilers x2 checks=193184 oracle/ABI,4928 FFI samples, no consistent gain, no promotion. Total local S181/S182 583864 scoped assertions and13846 samples. S183 GF2 C-only reference prototypes basis/state-nibble/exponent-nibble/combined; 5350 rows x4 x2=42800 oracle,1064 batched native samples, basis order and seven prime factors verified. Tables64/256/256/1024KiB; all generated in same process, init7.900371ms GCC and2.0775ms Clang. n32749 basis315.7->41.8ns GCC (7.55x); Clang234.3->34.4ns (6.81x). General mixed gains and extra memory, no STC runtime or frozen comparison. Hosted adds all15 frozen GF2 input/checksum checks per variant (60 per runner); not counted as local tests. Eight independent job matrix prepared with no same SHA duplicate. S181–183 local components executed separately; combined hosted entrypoint pending. Production NO-GO. Other classical V110/V117 families, compilation, process and GF2 speed acceptance remain open.


## S186 native bounded-period experiment

S181/S182/S183 exact source 091af91b9763dabc06e80dd5d6620d10143d4f1d tree 8b32ab35b8f160e0943f015901fa3e9bb1a5552c run49282468156 8/8 SUCCESS. S181 math76800 oracle; native89680 oracle+89680 ABI; S182 96592 oracle+96592 ABI; GF2 42800 oracle (including frozen subset) across two compilers. Hosted raw 3696 period,4928 closed,1064 GF2 samples plus 2450 math FFI samples. S181 bounded 23/42/1 GCC and21/43/2 Clang wins/within3%/losses vs S171 on66 test-only profiles per runner; extreme n near UINT64_MAX selected large gains, no general promotion. S183 combined 32749 GCC298.408->39.608ns (7.534x), Clang247.398->43.587ns (5.676x) vs independent C basis control, not frozen rivals or STC runtime. S186 opt-in standalone native emitter, pipe and clock from exact S171: guarded S181 bounded opcode1384B d4c0d1abfd316cf41945e9b56034fdba5ff3ebcba69dc8d432f2043314d8e2bb; only long eligible floor fallback >=2^30 changes, no optional ISA. Three copies use identical block, 9 changed prefix bytes and appended88B, exact prior locally assembled/hosted S181 bounded candidate. Full S171 oracle/live-home/ABI and frozen competitor suite preserved, additional independent period boundaries, exact S171 plain/timed control added. Native self-host/pipe/clock and frozen acceptance NOT_RUN at preparation. S177 remains separate candidate. No default promotion or production claim.


## S184 compact GF(2) and S185 jump cutoffs

Independent reference-only prototypes, no STC runtime promotion. S184 computes cyclic orbit basis from xorshift(13,7,17), Gaussian inverse, characteristic polynomial low64 0x13ed4a358913201, reciprocal low64 0x13fd0cd417496dc, portable multiplication and optional PCLMUL three-product Barrett reduction under pinned CPU. 8208B tables/constants vs S183 combo1048576B (table payload comparison, not entire process RSS); explicit init and CPU capability, no dynamic affinity safety claim. GCC/Clang local AMD EPYC9V74 each5350 rows x4=21400 independent matrix oracle and16384x2=32768 polynomial multiply checks; combined108336 assertions,1064 timing samples. Init46359/39068ns (local observed, no claim of stable cold cost); S183 combo faster on most large-exponent profiles. S185 four hybrid thresholds forward4/8/16/32 and reverse2/4/8/16, exact S183 table retained, independent matrix oracle5658 rows x5 x2=56580 checks,9940 timing samples. Local GCC 255 steps combo449.365ns vs hybrid16 24.081ns (18.66x); Clang446.118ns vs22.096ns (20.19x), n256 GCC417.487 vs14.668, Clang428.044 vs14.299. Large profile Clang32749 combo37.196 vs41.226ns regression, so no general promotion. Combined164916 scoped assertions,11004 raw batch timings. Separate release and UBSan trap matrix x2 compilers x2 probes; sanitized timing is not performance evidence. Local source SHA256 s184_poly.c654cfb69ab1afbc8690f81cf806d6d5cc863f2dca2120a2c5878306c87341602, test b9d37fb4422dddb920518a3f52b1326728496e69da04b681d33460c2a2de01cc, s185_hybrid.c1cfba11d74ab9e2f6dbb9943ddf6c6e80119ab1ea34da309dbdfd02f43ef7079, test3af91f41751bfb7e20407dde511184810e6d95a24cce99f7cb4686983de1c604. Initial Clang warning from shared option in compile-only command corrected before execution. Hosted workflow pending. Production NO-GO.


## S187 compact GF(2) map geometry

S184/S185 exact parent ad31c3d6678c370c31b733da249ab0f96fa644f5 tree f89032f32286234f5d9230d6b8f08272d647a611, hosted run49284107511 SUCCESS 8/8 (release and UBSan), all HW masks support PCLMUL, total329832 scoped checks across release and sanitizer,22008 timing samples (sanitized timings are not performance evidence). Local same corpus release and UBSan also329832 assertions, source blobs4/4 exact. S185 hosted Intel6975P-C n255 Clang combo387.7659 -> hybrid32 18.2207ns, GCC381.6536 -> hybrid16 22.5842ns; n256 Clang381.6926 -> hybrid4 10.4038ns, GCC382.6904 -> hybrid4 13.2058ns. S184 8208B payload, not whole-process RSS; no general performance promotion. S187 four new candidates: unrolled 4-bit map, 8-bit map with4-bit exponent, 8-bit map and exponent, guarded latter with forward<=12/reverse<=2 direct path. All preserve S184 polynomial proof and fallback, 73744B combined table/constant payload, optional hardware pinned context. Local AMD EPYC9V74 GCC and Clang each5614 rows x6=33684 independent matrix checks,67368 combined;1932 raw batch timings (23x6x7x2), reused rows not unique. GCC combo n32749 44.541ns, map88 20.318,guard20.609; Clang37.111/19.140/20.049. n255 GCC419.425/12.780/13.093, Clang409.905/12.299/12.771; dense exponent 0xaaaaaaaaaaaaaaaa GCC235.968/84.050/84.410,Clang216.419/77.806/83.693. Small zero/near-max and some profiles still regress, no general promotion. Local source SHA256 cc3f17cfaef2cbe3b75bf5c5710254502699bdd5277a35892d64cacd737e1ac5 and test283d2327ccd54fcf7bd9bc5ce4251b5ea97acf927fbcff7ad7f8ffb324875f43. S186 CI49284107282 active at preparation, no new branch update while active. C reference-only, no STC runtime integration. Production NO-GO.


## S186 hosted acceptance and S188 batch GF(2) diagnostic

S186 exact source ad31c3d6678c370c31b733da249ab0f96fa644f5 tree f89032f32286234f5d9230d6b8f08272d647a611 run49284107282 2/2 SUCCESS. Each136719 oracle/live-home-stack,2073 additional period edge rows,121 collateral ELF unchanged,54 frozen checks,15 GF2. Opcode1384B d4c0d1abfd316cf41945e9b56034fdba5ff3ebcba69dc8d432f2043314d8e2bb, emitter d4f37b55a7229e5b72d5d2b1600d50c76855c28911e030fe9de83f255f27b09b, candidate2056B 0d27f9bccf29e061d12cc982c6d03ffbac7772b18b9d7d56e4c4e863222f6672, body eb670a3dfca7cd7db60a17717b741a2e6a18bfa875fa1aa13974a8f249e483ee. Raw independent audit150984 samples,0 statistic/goal mismatches. GCC AMD9V74 27/27 kernel wins,Clang AMD9V45 10/27 wins17 losses, native/Python process54/54 wins, all three fivefold0/54. Paired S1718 wins2 ties44 losses. Correctness accepted, performance promotion rejected. S188 new independent batch API with separate or exact in-place arrays (partial overlapping arrays not specified), initialized existing S187 basis tables. Factor once per batch, or materialize a temporary 16KiB direct byte map once; no memoization across batch calls, setup included in every measured invocation, output all states and compare every state independently, not a checksum-only workload. Initial global table generation excluded from warm batch timing and remains separate. GCC/Clang local AMD9V74 1188 case executions each,906336 output/canary checks each,1812672 total; repeat corpus across compiler, not distinct cases. 88 profiles per compiler x4 x7=4928 raw batch timings. GCC factor63 wins1 tie24 losses, direct48/0/40, adaptive57/21/10; Clang factor63/0/25,direct47/2/39,adaptive55/19/14 (+/-3% band). Selected n32749 size4096 GCC baseline46.605->direct2.768ns/state,Clang37.915->2.702; n255 size4096 GCC411.139->2.812,Clang473.886->2.692; dense exponent size4096 GCC239.114->2.795,Clang230.166->2.692. Adaptive still regresses in some profiles, no promotion. Source local SHA256 d6e194dfdd787d6a79bbed137b1aaa44e030ce5e595d50dc28e67dde97bbd98c and test 6ec844571f5924eccb74623141286c9e2dd54a064a9c8f2e23c8bbfa8198867f. C reference-only; separate batch workload, not frozen single-call competitor acceptance. S187 plus S188 new release/UBSan matrices. No production claim.


## S189 setup geometry and S190 native GF(2) windows

S187/S188 exact parent cad2f3469d242a1d81de6591cfeab83ae9ba4a22 tree df949cc762e09cbd7da4a0ccddcfda3b8cad0cfc; run49286175797 and49286175837 both4/4 SUCCESS. Hosted S187 134736 matrix oracle checks and3864 raw samples; S188 3625344 output/canary checks and9856 raw samples; combined3760080 checks,13720 samples including UBSan (sanitized timings excluded from performance evidence). S188 Intel6975P-C Clang n32749 size4096 baseline34.472656/direct1.675537ns per state, n255382.12793/1.66333, n256379.72705/1.663086. Setup included, global init separate. No frozen single-call claim. S189 nibble temporary2KiB table and byte doubling16KiB table construction, direct one-hot source columns, new guarded policy. Local AMD9V74 GCC and Clang separate pinned CPUs, each1586088 output/canary checks in2079 case executions,3172176 total,8624 raw batches. Against S188 adaptive GCC new policy47/23/18 med1.10656 and Clang48/25/15 med1.11344; n32749 size4096 Clang S188 direct2.677->doubling2.342ns/state, n256-size batch10.545->5.685; GCC S188 direct2.746->2.450 at4096, 19.440->10.438 at256. No general promotion. Exact source SHA256 c560fd06654069e4365ebc3b820cbce2ae762ca736622a9366feb2ff9afb9fbb, test827b4898f11b87f643b0292461a806ef6c64422b3a1514e8b07d1df44f322110. S190 pure STC opt-in standalone GF2 window2/4 native source, no runtime C/Python; branch tree constant selection avoids table initialization, forward/reverse direction by nonzero digit counts, direct <=16 forward and <=2 inverse. Independent local mathematical model12288+30720 all-basis coefficient checks,576 full input rows per width,44160 checks total. Sources9617B/23128B, SHA256 79d132c7b2821ec9f4d8c506752f344721feb8ad44ff55fab36091c81762666b/e6173da1576641505c67155446a6aedfd6579b2fb9a44447f5a64c9bac003907. Native build/ELF oracle and frozen15 process comparisons with exact old S135 and five rivals pending hosted; no kernel clock timing or rewrite integration claim. Production NO-GO.


## S191 GF(2) unroll and independent native kernel timing

S189/S190 exact parent 6b0696f4a048d59a52515f99d0824ca404bfccfb tree f286c9efe6cc76eb8663451b28bcbbccdb7d1707, hosted runs49288047026 4/4 SUCCESS and49288047083 2/2 SUCCESS. S189 6,344,352 output/canary checks,17,248 raw batch samples including UBSan, release policy vs S188 adaptive GCC53/24/11 median1.09925,Clang46/30/12 median1.15305. S190 each43,008 basis coefficient and1,773 native oracle checks; exact S135 ELF10248B c532aeb6d63022e5fb2b8d63e3c6b3660f4ef66712ff01d3668d57a60b6eef79; w2 12816B 9f7e0ab4e7a2273009c977a72634adc5a700b06e838c386ce6727c41523c461e; w4 29040B d1a390156ee5b27ce42d0af63370da648f8df91bc235700913eeecf840b44edf. Independent raw audit31,680 samples,0 median/P95/P99/MAD discrepancies. w2/w4 each30/30 native and Python process wins vs five rivals,0/30 fivefold. S190 kernel NOT_RUN. S191 creates two pure STC opt-in candidates unrolling 4/8 coefficient steps, extra steps after polynomial exhausted contribute zero. Source23458B 954abce5607af77ac7dc85ceb1a321a269b70db843d8ecefef2ae882aee4cf32 and23898B a2caadc6223560e09912156dc6eae89da91cfbee7857ad930a20318136160786. Local independent model 33,918 coefficient/input pairs x2 equivalence,1,344 full input rows x2 independent matrix oracle,70,524 total; not actual native execution. New separate kernel harness reconstructs S171 plain and clock emitter via native fixed-point build, pins exact historical binaries, asserts unmarked ELF equality and exactly two raw syscalls, inserts clock after 3 input declarations and before computation/local initialization, fixed frame/array allocation precedes measurement; frozen15 inputs with unchanged five reference sources and101 measured samples per program after5 warmup. All five STC candidates retained as controls, no source/profile specialization, no score subtraction, not replacing S190 process measurements. Native/clock acceptance pending; no rewrite or default promotion. Production NO-GO.


## S192 sparse stride eligibility and threshold diagnostics

S191 prepared parent ba9337c52fc0ed68759f9d2221a857ca90c029ec tree ce7d7604f52afaeccfb99a733282d34e6210f980; two STC source blobs exact local Git hash 91cb44b6d9ffae485a126e0cd481ea1e62f61b33 and 9bed00113272d94bb182f91f4365025eaa89e77f. S192 two distinct test-only candidate sets derived from exact S171 opcode. Wide: one/two low-bit clears instead of three, no sparsity check, or compact sign normalization. Adaptive: keep existing dense/width guard, reroute only sparse wide stride into SSE2 for n<=512/1024/2048 or 512+compact; guard already proves256<=n<=32768 before 16-bit comparison. Exact opcode lengths1296/1320 and all8 SHA256 pins in source. No optional ISA, no emitter change. Local AMD EPYC9V74 GCC/Clang pinned different CPUs: each set 120000 scalar oracle+120000 GP/XMM0..15/stack ABI; full-u64 2048 rows x5=10240 oracle+10240 ABI per set once; total520960 checks across two sets,15120 measured batches (108 profiles x5 x7 x2 compilers x2 sets); repeated deterministic rows not unique. Wide GCC one26/47/35 two32/53/23 none21/55/32 compact15/78/15, Clang28/50/30,33/54/21,27/38/43,13/72/23. Adaptive GCC threshold51222/54/32,102431/63/14,204828/57/23,512+compact29/68/11; Clang32/57/19,33/55/20,33/52/23,27/61/20 (+/-3%). Selected Clang n256 stride0x4000000000000001 base137.450ns->512 threshold25.528ns; n1024 same base124.304->1024 threshold79.988; n20000 same base159.176->1024 threshold159.456. Unconditional sparse vector n20000 often >10x slower, guard retained. No general performance promotion. Local C probe SHA256 75337d3c2d03d17d5e8daedfa1012f0b1ef423e6f732bf13454e1147ace4ff47; combined repository entrypoint not locally executed (native binaries and full check separate). Four hosted jobs and S191 separate two-job frozen GF2 clock workflow prepared, production NO-GO.


## S193 native GF(2) branchless masks and fused polynomial experiments

Exact S192 parent 9b21beced395eee6459ab5a787ddb0f326d04739 tree 0e27a7b5a10d61ddbfa468cc67ab54f11a352597. Hosted S191 run49289954682 2/2 SUCCESS, both AMD (9V45 and9V74), 11520 ordinary/clock oracle executions across two runners, 30300 kernel samples, independent median/P95/P99/MAD recomputation 0 discrepancies. S135 wins7 ties1 losses22, W2 11/0/19, W4 10/0/20, U4 8/0/22,U8 9/0/21; all0/30 fivefold. AMD9V74 n32749 fastest Rust1012ns vs W4 2023ns, AMD9V45 Rust1603ns vs W4 2153ns. No Intel GF2 evidence in this run. S192 run49289954638 4/4 SUCCESS on Intel6975P-C and8573C: 4*(60000+60000+10240+10240)=561920 scoped oracle/ABI checks,15120 raw batches; wide no-sparsity variants severe regression (~30x), adaptive still mixed, no promotion. S190 extra regression run49289954531 2/2 SUCCESS, not new performance promotion. S190 trigger narrowed to exact three source files; changing the workflow itself intentionally may cause one additional regression run. S193 pure STC eight opt-in sources: 2/4-bit coefficient windows x mask/shift/fused/fusedmask. Faster direction selection uses half-width shortcut (ties may choose inverse, exact identity), otherwise scans only nonzero prefix and counts all-ones digits against full width. Branchless multiplication by one-bit coefficient, alternative shift/sub extraction; fused mode combines coefficient polynomials modulo X^64+0x13ed4a358913201 and evaluates once in original xorshift basis. No change to original lookup constants. Local independent Python model 8192 polynomial multiply checks vs long division,16432 direction checks,8960 independent matrix equivalence checks across 1120 input rows and8 candidates; total33584 scoped model checks, not native executions. Native ELF/clock oracle and original frozen15 five-rival comparison with exact old controls pending; four compiler/width jobs, no runtime C/Python in new sources. Existing fixed workload and score unchanged. New source SHA256 pins: {"gf2_s193_w2_mask.stc":"0060457b912d324e9d9b2eb1cfd0d3593fc329de208448bb8761ae822b9f44ad","gf2_s193_w2_shift.stc":"471c975dae577bac08ec0d84960ff911a84dd5defb6a4e38aa65a68f1cfc848f","gf2_s193_w2_fused.stc":"cc8867f01132d7b16d9054ccd89d8c56e4d192cd3b0db128a0f19a8ad254f92b","gf2_s193_w2_fusedmask.stc":"e948b97f4ff478be377f3ede26b6b6de667d3f1e20df5f2910d472a7e1ffc358","gf2_s193_w4_mask.stc":"5b4a86a794b67ff16f22b770bd04c82e45877cfa554abd095df6da63be2de950","gf2_s193_w4_shift.stc":"ba56b9752ddeedd819ded59f5fd104f33547eb864652ea75edeb28fded774ca3","gf2_s193_w4_fused.stc":"ab2d4307461a9cfe376cb1fa67b095b202ab57cee0e0ce37e9329f35611ef188","gf2_s193_w4_fusedmask.stc":"7da8e517a0799c0627a1435d134e9d912b68ec9bc499d24cb0c5a2c44a247a00"}. Production NO-GO.


## S194 carry-bounded mathematics, S195 native assembly, S196 opt-in STC integration

S193 exact parent 7df159d74b2682c973cde1591dff25e21be7f87b tree 6f27ee1ff051656d16857ff9d43b05306371287f run49296245243 4/4 SUCCESS, width2/4 x GCC/Clang; 673 unique rows per job, 4038 ordinary+4038 clock oracle per job, 32304 executions total, 66660 raw samples independently recomputed, 0 statistics/goal errors. Three runners Intel Xeon6975P-C, GCC width4 AMD EPYC7763. New eight native ELF variants all correct, no runtime C/Python, no frozen fivefold. Intel Clang w4 n32749 S1358455/control2790/mask2412/fusedmask2344ns vs Rust878. AMD GCC w4 n32749 control3116/mask2635 vs Rust1342; no promotion. S190 workflow-change regression run49296245515 SUCCESS, no new result credit. S194 independent C proof: normalize negative stride by reversing sequence; admit two-term magnitude 2^k +/- 2^j, 0<=j<k<=63, n<=2^(k-j). Low field incurs at most one carry or borrow. Each segment's high field is consecutive integer XOR and low field a power-of-two progression. Local AMD EPYC9V74 GCC/Clang each12072 unique rows,30434 scoped checks (two native/C outputs and admitted C direct), total60868. 1764 raw timed batches. GCC n32749 stride0x3fffffffffffffff S1713030.607->C8.078ns; sparse high+1 164.443->7.609ns; dense cases can regress. S195 exact x86-64 candidate1856B af1256259c2e9b9909286d9ea58946662ae07ccb14b70cd79d8ecb476b8d50b9, 560B position-independent prefix + exact S171 1296B unchanged suffix, no external relocations, no optional ISA. Local GCC/Clang final run each12194 unique rows,24388 native oracle,24388 full GP/XMM0..15/stack ABI,6310 independent C short-path oracle,55086 checks each,110172 total (overlap with S194, not unique new inputs). Paths per runner C reference fallback5884,one segment3154,two3156. 1764 raw samples. GCC/Clang 63 profiles, native candidate wins37/39, ties within3%9/7, losses17/17, median2.80546/2.78578. GCC n32749 stride0x3fffffffffffffff 2851.629->8.098ns; Clang2350.668->8.295. These are local diagnostic wrappers, not frozen rival claims. S195 assembly/C/test/ABI generator local Git blob pins respectively6765d29d1fd91fd93802570f80b3186c0ec71847,f076348cd5b224ca824bf2c7a9b646c0147599a2,1c22521a3d7a48badf48c34cade968a0c32c2265,41fa14564ab7b34854992002c687d1e5f6147906. S196 experimental normal/pipe/clock STC emitters generated from exact S171 sources, identical S1951856B opcode, original S186 suite preserved with added split boundary rows and exact S171 controls. Real self-host, collateral, live homes and frozen performance pending hosted. No default promotion. Four S195 release/UBSan jobs and two S196 native jobs. Sanitized timing not performance evidence. Production NO-GO.


## S197/S198 quick leaf and carry-split layout experiments

Exact S196 source 596ed6ca31a022b3829ccec67cab4e5076accce3 tree 2689a474f77ae3a9e04625deccaf031c28612877, hosted run49297906795 2/2 SUCCESS on Intel Xeon6975P-C. Per runner146231 distinct XOR rows+146231 live-home/stack checks; 584924 combined executions. 4096 additional opcode/ABI rows each,121 collateral ELF unchanged,1635 exact fallback mutations,54 frozen and15 GF2 checks per runner. Actual opcode1856B af1256259c2e9b9909286d9ea58946662ae07ccb14b70cd79d8ecb476b8d50b9; emitter da948b99604065051945469ed4f5ae2e20dfe7116b22a58ee5e9e3dd30439e73; candidate2528B d5fcc9b5cf145f4d63d43ae5a7f4a206fb07142b7452079cdea70c0fb1e6b010, body e1d4ba5d5ac44f78e0732bc81125667c20ce8490cb06684269a339c86178b1ce. Independent audit150984 timing samples,0 statistic or goal discrepancies. Kernel24/54 wins,30 losses, native/Python process54/54 wins each, all0/54 fivefold. All30 losses simple stride families (zero,one,negative,pow2,negpow2); paired S1717 wins47 losses. No promotion. S197 retains original quick leaf bytes and redirects only generic entry (first5 push bytes reproduced on fallback); filter variant rejects non-two-term magnitude before saving arguments. S198 fast and unit variants specialize magnitude one using prefix XOR formula, fast also uses conditional XOR general pow2 leaf, unit retains original general power-of-two tail. All preserve exact generic body and S195 carry-bounded path; no new ISA. Local release on AMD EPYC9V74 GCC/Clang pinned sequentially, S197 initial four-variant207724 scoped checks, S198 final six-variant305276 scoped checks across 12194 rows per compiler (same rows, not unique new corpus); final 7644 raw batch samples, 91 profiles per compiler. New fast vs S171 GCC43/14/34 med1.02545,Clang50/19/22 med1.09765 (+/-3%), against S195 GCC22/20/49 med0.96207,Clang27/22/42 med0.98919. Clang n32749 stride1 S1953.912->fast2.797ns, stride0x3fffffffffffffff S1958.295->fast8.881ns; no overall promotion. Exact leaf1856B bcba06e4d0fe83d6c5e9379149f1650629d17c10b18d2ae62477247e7feff1c1, filter1928B 681582a53d0bb6c8a1b3798da0f480130304424ab4b38c6d076e10c231128440, fast1880B 4df62dbcfba158cac6c9fb39e16a5e31abd70332653bdca072ef9737c4887ff4, unit1904B 42dbae7ae51c7dfb517cc7c72f4307323680eb5d29c7841de3bcc1ead842b8d1, all no relocations. Test-only assembly/C diagnostic, no STC emitter changes, four hosted Release/UBSan jobs pending. Production NO-GO.


## S199 register-only GF(2) native opcode experiment

S198 exact parent 24841acacedc3168f5cb1ab4a0dd99630cc1235a tree 55a90f26042e19c82aa28ba770f3f7594fd29bef, hosted49301493746 4/4 SUCCESS (Intel6975P-C and AMD7763), 610552 scoped checks, 15288 raw batch samples including UBSan. Four binary pins matched on all jobs. All new variants below S195 median on both release jobs. No promotion. S199 standalone stack-opcode diagnostics: 2/4-bit windows, branchless and branch coefficient evaluation, four-step unroll, register-only inner loop with embedded 2048/4096B polynomial coefficient tables. Generic x86-64 scalar instructions, no relocations, no optional ISA, no runtime external data or C/Python dependencies in opcode. Independent Python matrix oracle, all basis coefficient checks including identities, full u64 rows with arbitrary n,i,x; local GCC/Clang AMD9V74 each 9327 unique rows,49152 coefficient+46635 output+37308 ABI checks =133095 per runner,266190 executions total,1820 raw samples. Baseline C matrix is independent diagnostic, not exact frozen five-rival benchmark. Local GCC n32749 C matrix527.343 -> w4branch360.799ns, Clang356.165 -> w4 348.696ns. GCC w4u4 13/26 wins and Clang11/26 with +/-3% tolerance; many sparse powers and dense cases regress, no promotion. Four exact opcode sizes2424/4480/4616/4480, SHA pins in probe. No emitter integration; hosted release and UBSan pending. Production NO-GO.


## S200 static GF2 linear maps and S201 near-power XOR experiments

S199 exact parent 74e88efd45f22c3c376c21aa058cb7746f5890a0 tree 6aa9e67ea82eaee12240a4d1cd5dc3e13ee0da74, run49302487174 4/4 SUCCESS, 532380 scoped checks,3640 timing batches including UBSan. All opcode pins match; GCC W4 branch 32749 319.302->298.308ns, Clang319.550->321.765. Dense and single-bit cases regress, no promotion. S200 three generic scalar x86-64 standalone opcodes, 2/4 exponent bits and 4/8 state bits, embedded direct linear maps with zero runtime initialization, 524904/1049192/4194808 bytes total. Exact table and opcode pins in probe, no relocations. Initial assembler reserved offset symbol corrected before tests. Local AMD9V74 GCC/Clang each9327 rows,49152 prior coefficient checks,720896 independently checked map entries,74616 output oracle,65289 ABI =909953 each,1819906 total;2912 timed batches, reused rows not unique. GCC n32749 ref534.487/tab44 28.023ns, Clang287.156/27.311; GCC dense exponent1476.302/337.280, Clang873.390/268.535. Table44 GCC24/0/2 wins/ties/losses med4.58718, Clang21/0/5 med2.81632 vs diagnostic C ref. No cache-cold or frozen rival claim, substantial code/data footprint, no STC emitter integration. S201 generalizes S195 carry bound to 2^k +/- b, 1<=b<=65535, k>=16, (n-1)*b<2^k, independent near-power prototype uses exact native S171 for the low field, S195 fallback. Local GCC/Clang each11330 unique rows,33990 oracle+3070 admitted output checks,74120 total,2940 raw samples. GCC n32749 stride0x4000000000000016 S1952770.436->193.727ns; Clang2652.252->190.969. General medians0.88944/0.88533 vs S195, early filter and unit stride regressions, no promotion. Separate GCC/Clang Release/UBSan matrices. Local test sources pinned by Git blob verification before push. Frozen 5x remains open, production NO-GO.


## S202/S203 compact GF2 maps and sparse/SWAR dispatch; S204 standalone frozen diagnostic

Exact S201 parent 33fd5eea0e34f6e567a666424815c9fd7899446b tree aa2f36d06a2286415abcab224815f500745c05d9. S200 run49304556714 4/4 SUCCESS, 3639812 scoped checks,5824 batches including UBSan. S201 run49304556716 4/4 SUCCESS,148240 checks,5880 batches. S200 Tab44 Intel6975P-C GCC26/26 and AMD7763 Clang25/26 wins vs diagnostic C matrix at +/-3%, median5.72995/3.38276 (upper middle used by log audit); Intel n32749 332.263->21.562ns, dense757.809->171.012. S201 Intel near-power n32749 S1952842.322->224.846ns, AMD2559.914->232.131; general median below1, no promotion. S202 3-bit compact table omits identity digit and includes padded top group, exact table630784B vs1048576B, independent verification including padded entries; sparse BSF skip for 4/3-bit windows. Local AMD9V74 GCC and Clang 9455 rows each,209920 map+47275 oracle+37820 ABI=295015 checks each,590030 total,1820 batches. S203 parallel nibble occupancy and guarded high single-bit dispatch preserve S200 generic path and table; local GCC/Clang9455 rows each,209920+66185+56730=332835 each,665670 total,2548 raw batches. Same categories reused, not distinct inputs. Clang n2^40 Tab44 22.023->Guard44 7.281ns, dense241.079->SWAR44 214.885ns. GCC n2^40 20.824->7.267ns, dense302.279->228.101ns. Mixed median and regressions; no promotion. S203 combined hosted matrix uses all five new variants and exact Tab44 control; exact SHA pins in prepare. S204 separate native assembly ELF wrapper with raw syscall clock and unchanged V110 C/Rust references, frozen15 input corpus, 101 scored samples per candidate/rival per profile. Local guard44 ordinary/timed wrapper400 checks PASS. Full S204 runner acceptance NOT_RUN at preparation; no STC emitter integration claim, no replacement of prior frozen scores. Main unchanged, production NO-GO.


## S205/S206 cold GF2 layout and small matrix

Exact S204 parent 10e55d89a37e6beb57ead776fae53b390cd0c9b1 tree 45bfa5b6fba060370cc1ddd5b2eacf569848d470. S203 run49306337034 4/4 SUCCESS,1331340 oracle/table/ABI checks,5096 raw batches including UBSan. S204 run49306337016 2/2 SUCCESS AMD9V74 and Intel6975P-C;8448 ELF oracle+576 invalid+8192 matrix inverse,33330 frozen samples, independent median/p95/p99/MAD and goal recomputation 0 errors. All six native standalone candidates0/30 wins and0/30 fivefold. Intel n0 fastest255ns vs inline Tab44 1083ns; n32749 1044 vs1678; n2^40 359 vs2743. No STC emitter acceptance. S205 identifies control-flow jump over 1MiB inline table as avoidable code page fault. Move unchanged S203 guard44 map to read-only separate ELF segment, contiguous code; no prefault or timing boundary change. Second variant raises direct forward cutoff4->16. S206 portable scalar single-bit matrix with 65536B static forward/reverse map, SWAR direction, no optional ISA, no runtime initialization. Table SHA256 60e029e83025b5a8acb32ee45f5cef149971c8b9964a3f4b04f418f97fda9821. Local AMD9V74 four variants plain/clock, 1472 boundary/invalid checks and4096 random native outputs,8192 independent table entries =13760 scoped controls. Local 12 profiles x4x31=1488 timed observations (first two-way layout pilot744 additional observations kept separate). Local n0 inline981/split120/short140/matrix140ns with median minor faults6/5/5/5, n8 1021/1512/130/131, n2^40 1823/1352/1342/1372, n32749 1241/1582/1603/1603. Mixed cold outcomes, no promotion. Empty diagnostic median101ns,101 samples (not frozen score; no subtraction). New hosted frozen comparison 4 candidates and5 unchanged refs, ordinary/clock oracles, raw minor fault counts and empty-clock baseline, separate code/data segment proof, no W+X or dynamic interpreter. Standalone ELF diagnostic, not STC emitter integration. Main unchanged. Production NO-GO.


## S207 optional GFNI vector linear-map diagnostic

S206 exact parent 9e45008d4e9b4fa799e111ceaabd77f6cf26e41f tree e3949da22fb4357707d62d6b3d3cba0cebd4b067; hosted49307450494 2/2 SUCCESS, AMD9V74 and Intel6975P-C,11776 native ELF oracle+384 invalid+8192 inverse+16384 independent matrix entry checks=36736,27270 frozen samples and202 empty-clock samples, independent raw statistics and goal checks0 mismatches. Each runner short5/15 wins10 losses, inline0/15, all0/15 fivefold. AMD n0 inline1773->short351ns, Intel1286->187ns with process minor faults5->4; n8 AMD1943->360,Intel1596->221. Empty clock med311/172ns respectively, exceeding fastest-rival/5 on the shortest profiles; not subtracted and no universal hardware impossibility claim. Large table-touch cases remain poor. S207 vector matrix C reference-only: 8 input byte broadcasts, eight GFNI affine transforms on eight 64-bit output lanes, XOR then extract low bytes, optional AVX512F/BW/GFNI gated by compiler runtime CPU checks after pinning. Scalar fallback and explicit test-only disable; no dynamic affinity/hotplug or concurrent initialization safety claim. Local AMD9V74 each GCC/Clang22434 independent oracle+2769 forced fallback checks; combined50406 final scoped assertions,532 raw warm timings. Initial local corpus repeated before forced fallback addition, not counted as new final checks. Initial GCC n2^40 scalar30.487/vector8.949ns, n32749 548.324/114.562; this is not faster than S200 Tab44 on all profiles. Two64KiB runtime-generated table representations, cold/init excluded from timing. No STC emitter integration, no frozen performance promotion. Source Git blobs2250de1dd92250be0c04b72d99dfe8f1b6540246/addac8ea352af9dcd0850a0c7dfdb73e6a6b15d2. Hosted release/UBSan four jobs pending, actual ISA coverage reported rather than pretending unsupported hardware ran vector path. Production NO-GO.


## S208 single-page GF2 polynomial diagnostic

S207 exact parent a0b4f73fb1ae7c51ddca3d327017360374f0a4bf, tree 92d636c50c17995100666bab6f1b8bcc85e943a0; hosted49308100525 4/4 SUCCESS,100812 oracle/fallback checks,1064 warm samples; actual GFNI3/4, AMD7763 Clang UBSan scalar-only. S208 compact 2/3/4-bit polynomial coefficient tables omit identity digit, zero windows optionally skipped using BSF and exact bounded division by3, direct forward<=16/inverse<=2. Local initial reverse-offset bug caught and corrected before acceptance. Clock ELF .text (including all compact coefficients for inline variants) fits a 4KiB executable page: W2, W2skip, W3skip; W4split uses read-only data segment. No optional ISA and no runtime initialization. Independent local AMD9V74 plain/clock native output and malformed-input checks3520 PASS, 1488 raw warm-independent process body observations with faults, local W3skip n32749 571ns and n2^40 290ns; W4split1132/871ns; no comparison promotion. All inline variants median5 process minor faults vs W4split6 in table-touch cases. Local source blob pins gen5d3ebe5453476e2518cab0bbf2aecce131acc3d5, assembly3cc9076bd440da6147b61e8f9a6a4a07e8527479, clockb20e23d228678630a87c988088d2bedc565eb17f. Hosted comparison includes exact S206 short control and unchanged frozen five rivals, all-basis polynomial coefficient proof including padded 3-bit top entries, no timer subtraction, no STC emitter integration. Production NO-GO.


## S209 fused polynomial PCLMUL diagnostic

S208 exact parent 5baf8d03520c4f8766ec92aa5636f97f25b97747 tree 8cfd099cf713de341316d98e08b7fa0ccfe092ae, run49310817396 2/2 SUCCESS, per runner8640 ELF oracle+240 malformed+4096 inverse+62720 coefficient checks=75696, total151392;30300 frozen raw samples,0 independent statistical/goal/fault median mismatches. W3skip21/30 wins9 losses, W2skip20/30, W2 20/30, all0/30 fivefold. Intel6975P-C W3skip15/15 wins, Xeon8573C6/15. Matched S206 short controls 5/30 wins. No STC-emitter acceptance. Intel6975P-C n32749 control2896->642ns vs fastest1347, n2^40 1952->379ns vs399; 8573C n32749 2530->763 vs861, n2^40 2191->466 vs367. S209 reference-only C diagnostic fuses polynomial coefficients modulo characteristic polynomial with portable fallback or PCLMUL three-product Barrett reduction, evaluates combined polynomial once in original xorshift basis, 3/4-bit windows and four-step eval unroll. Local pinned AMD9V74 GCC/Clang each3321 rows x5 oracle=16605,8192 independent polynomial long division checks,18155 forced fallback checks=42952 each,85904 total;1330 raw warm batches. GCC n32749 sequential415.164->fused4u121.988ns, dense2387.237->304.795; Clang474.217->125.270 and2967.843->334.282. These are C diagnostic controls, not frozen independent rivals or cold ELF results; runtime init excluded. Optional PCLMUL support cached after CPU pin, explicit forced fallback test, no dynamic affinity guarantee. Exact local Git blob pins7d583bf6b2603a7d778593636276945fd07741d1/4c4b4f3e51163d6cbd240ac030d956234f22d691. Hosted release/UBSan pending. No default promotion or production claim.


## S211/S212: STC-first experimentation and opt-in GF2 opcode

Exact parent 4b697e2f4a33144bad6b999f389ff88a47c82c50 tree c2c62a8953c82a9a9e9006345260ad42976358dc. S209 run49311428350 4/4 SUCCESS,171808 scoped checks,2660 raw warm samples. S210 cyclic basis C pilot local only (not published or promoted). S211 opt-in new external IR opcode52 consumes n,i,x and pushes result, main-only operand0, uses exact previously local-tested 2864B S208 compact3 machine-code block SHA256 2255b1e0a7d440645d66ae5c9139c057896860c0e899efa0cd461d8174e93bcc, with 400B code and 2464B coefficients. Prior local wrapper oracle and ABI reported 4448 rows; full STC self-host and ABI not claimed here. Existing op50 preserved. Three experimental STC emitters derive from historical S171; no parser or default rewrite change. S212 pure STC coefficient generator calculates forward/inverse tables for widths2/3/4 via portable polynomial multiplication, no embedded tables. Separate pure STC table-free binary-exponentiation GF2 algorithm, no external code/data or C runtime. Hosted proof requires exact self-host normal/clock, pipe-source compilation parity, rejected bad opcode/arity, collateral byte identity, STC-generated coefficient bytes match independent generator and opcode suffix, ordinary/clock oracle and frozen15 five-rival body scores. No assertion that the new source is faster or accepted before hosted run; explicit op52 IR construction only, automatic frontend rewrite remains open. User preference: new algorithm prototypes in STC where feasible; C reserved for independent reference/ISA diagnostics and initial historical bootstrap. Main unchanged. Production NO-GO.


## S213 historical replay start: S209 first

User requests STC-first prototypes and replay of earlier C/Python algorithm experiments, S209 first. Four pure STC sources port sequential width3, fused width3/4, fused width4 four-step eval, plus independent STC polynomial multiply. Original exact 3321 S209 rows and 8192 polynomial products will be replayed natively; no claim of PCLMUL hardware equivalence (lowering still open). Fixed S211 clock IR to store three input values in locals before op41 and reload them inside measured body; depth invariant preserved. Historical replay backlog records open work without reusing prior PASS counts. S212 and S213 share the same CI workflow, no duplicate run. Production NO-GO.


## S214 S209 hardware-lowering replay preparation

S211-S213 exact 9d96cd88397f1acb0d0b69d1ee5478ceb8a843ec tree 6703e89512913c37763624480872e1143f1573cb, run49314814945 2/2 SUCCESS Intel6975P-C and AMD7763. 42952 original S209 scalar and multiplication oracle executions across two hosted runners, plus22240 ordinary/clock native outputs. STC coefficient generator exact byte matches width2/3/4 (1536/2464/3840B) on both, self-host normal and clock fixed points, pipe compile parity. 39390 raw frozen samples independently audited 0 mismatches. Op52 16 wins1 tie13 losses, 0/30 fivefold. S209 pure STC scalar algorithm replay accepted for four variants, hardware still open. S214 new opt-in main-only op53 consumes a,b and pushes reduced GF2 product, operand0 CPUID PCLMUL check with scalar fallback, operand1 forced scalar; exact272/72B no relocations. Local AMD9V74 GCC/Clang wrappers each12816 pairs x2 oracle and x2 ABI checks,102528 scoped checks total. Hardware checks performed per invocation, no cached feature policy or dynamic migration claim. Three experimental pure-STC emitters contain exactly these opcodes. Test-only guarded IR replacement matches exactly one scalar STC multiplication loop, rejects modified coefficient or entering external edge; production frontend rewrite NOT_IMPLEMENTED. Replay of original S209 3321 rows and8192 multiply inputs with both modes, separate clock and frozen comparisons pending. Native emitter must self-host and old XOR code remain unchanged. C not used for candidate runtime, independent Python orchestration/oracle remains. No default promotion. Production NO-GO.


## S215-S218 historical STC replay expansion

S214 exact parent 38e2205eacd452a34917e9614c84127d812c2c76 tree fbf2727aff611614945d08cc6adf7fc524b18822, run49315924633 2/2 SUCCESS Intel6973P-C and6975P-C, 87120 scoped native oracle checks,39390 raw frozen samples independently audited 0 errors. Hardware PCLMUL variants0/30 wins (one tie for fused4u), forced fallback fused3 one win. GCC n32749 W4 hardware5372ns vs forced scalar1585 and fastest845. Per-multiply CPUID/register overhead suspected, not proven. No default promotion. New four-lane GCC/Clang matrix: S215 portable STC compact windows2,2skip,3skip,4skip plus exact op52 and S208 original input corpus/frozen15; S216 self-host STC matrix generation, byte-affine scalar execution and original S207 corpus; S217 self-host STC map generator for 2/4,4/4,2/8,compact3/4, plus three feasible table-runtime geometries and original S200/S203 input corpora, Tab28 runtime exceeds current 131072-word array arena; S218 pure STC near-power admission and segment decomposition with wide floor-sum fallback, original S201 corpus. Raw cold batch timings include init/IO, not comparable with historical warm C scores. Hardware-specific GFNI/SWAR/layout/ABI and other historical C sources remain open. All new lanes pending hosted execution, not claimed PASS. Main unchanged, production NO-GO.


## S219 STC syntax correction and S220 historical floor-sum replay

S215 exact parent 7b3f5d4d358a9a6915f6f51f523b73acae2ad6eb tree 18104fb5f10e9b9fb26e8d382feead224829bbac, run49318298198 compact2/2 SUCCESS, matrix/maps/xor6/6 FAILURE lexer65 (slash operator unsupported). No algorithm failure inferred. Compact 864 original rows x5 ordinary and clock per runner,17280 output checks;30300 frozen samples independently audited0 errors. Both AMD9V74 runners op52 15/15 wins (30/30), portable source variants mixed; all0/30 fivefold. Identical op52 ELF3440B f9eba68a7563533fee4b9f6041d17abaeceb55c334fb560dbebbc158bc61ab18; portable W2/W2skip/W3skip/W4skip 12936/13016/19416/29240B. S219 replaces dynamic divides by supported fixed shifts or modulo/threshold bit extraction and exact serial division for bounded drift, single terminal exit with explicit guards. No change to compact files or scores, compact lane omitted from correction workflow. S220 adds S179 pure-STC parity floor plain/reflection/initial-mask algorithms using existing self-hosted software wide multiply/divide sequence; original4096 rows per mode pending, cold batch timings separate from frozen. Correction+floor matrix 8 jobs; no acceptance before execution. Production NO-GO.


## S221/S222 historical period and GF2 hybrid replay

S219/S220 exact parent 6b7c4abef510f559e6ed425d610fa91b6e8fe099 tree 73573d2ef4baaae70f0f7eb324142002b0ac94d2, run49319111636 8/8 SUCCESS. Matrix each8192 exact forward/reverse words+8192 affine words+11217 scalar and11217 portable affine oracle =38818, total77636. Maps each799744 exact generated table words+56474 original runtime oracle =856218, total1712436. Near each11330 original outputs+11330 admission checks, paths8260 fallback/1543 one/1527 two, total45320. S179 floor each4096*3 oracle,24576 total,840 raw cold batch samples. Total1859968 scoped checks across 8 jobs, including repeated table matches, not unique inputs. Floor reflection >3% win20/20 on both runners, upper-middle ratios1.359/1.384; initial mask20/20 ratios1.354/1.383 vs pure STC plain with identical cold batch scope. No frozen promotion. S221 port S181 period math normal/reduce/complement/reverse; safe full-width count and low residue, power-of-two wrap, original7680 rows and35 timing profiles. S222 port S183 four geometries using STC-generated basis/state/exponent/combo tables and S185 five threshold variants; exact original S183 5350 +15 frozen and S185 random corpus; cold timing subset separate from prior warm C metrics. New state/exponent table checks distinct from reused dependency tables; no hardware ISA claim. Pending 4 hosted jobs. Main unchanged, production NO-GO.


## S223 historical cyclic polynomial STC replay

Exact parent 7535eae66f05d6651917f54d1d4403713452b4e6 tree 105995485537fa82aa94cb76c338944f8d8b1abb. While S221/S222 runs, independent pure STC port of S184 cyclic basis Gaussian elimination, inverse basis, characteristic polynomial and Barrett quotient derivation, nibble basis maps and forward/reverse polynomial tables. Candidate does not rely on embedded polynomial constants; independent reference validates generated 1154 words incl p/mu and every basis/map/coeff entry. Original S184 random seed184,16384 polynomial products and original run corpus, both previous basis/combo controls replayed in STC. All19 original named timing profiles as cold batch incl init/table load/IO only; not historical warm comparison. Hardware PCLMUL path and ABI remain open; no default promotion. Separate compiler-paired workflow, no matching duplicate. Hosted acceptance pending. Production NO-GO.


## S224/S225 historical map and batch replay

S221/S222 run49320063643 4/4 SUCCESS: S181 original7680 rows x4 modes per runner,61440 oracle; S183 original5350+15 frozen rows x4 per runner,42920 oracle; S185 original5658 rows x5 per runner,56580 oracle; new state/exponent65536 words per runner,131072 matches, dependency139264 words per runner not counted as new. S221 reverse medians1.556/1.476 and33/35 >3% wins each vs pure STC normal, cold batch incl IO. S223 run49320556170 2/2 SUCCESS: each5350 scalar+10700 control+16384 product+1154 generated words=33588,67176 total,798 cold raw timing samples. Generated characteristic polynomial0x13ed4a358913201, mu0x13fd0cd417496dc and exact table SHA256 1cfeefe1f77f2bb4ef3735e16d85fb0ac88d0f3d34c19a3ad65e0aa550803ac0. Hardware not promoted. S224 derives S187 eight-bit to/from and exponent maps from S223 STC-generated nibble maps, portable scalar variants and old corpus. S225 factor/direct recurrence/nibble/doubling/policy and exact original S188/S189 input/canary corpus with separate compact combo baseline and STC dispatcher. Baseline identity maps omitted to fit existing array arena; no actual C pointer ABI equivalence, explicit disjoint/in-place STC array canaries; 4096 cold benchmark no adjacent baseline canaries due capacity (original oracle corpus max2048). Hardware PCLMUL/SWAR lowering open, cold subset not warm C benchmark. No default promotion. Pending4 hosted jobs. Production NO-GO.


## S226-S228 historical carry split, window and exact SIMD replay

Exact parent 96d3d221a1720c5b84197ec7f22fc318d28c0b58, tree 07f70efca5e07787a2944e4e21805b04212c6493. S224/S225 run49321673724 4/4 SUCCESS. New S226 pure STC floor control, carry/borrow split and quick power-of-two paths with original S195/S198 seed194 corpus and independent admission. S227 four pure STC window variants with original seed199 corpus and STC coefficient output compared against original full tables and matrix basis proof. S228 test-only exact historical opcode lowering: original S195/S197/S198, S178 and S192 wide/adaptive and S179 closed form reconstructed from pinned assembly/bytes, compiled into an isolated STC emitter and self-reproduced; candidate ELF executes original bounded corpora plus full-u64 corpus. Original assembly generation remains external for reproduction; not a pure STC assembler or new default. Register/stack ABI standalone replay remains open. Cold batch subset is diagnostic only. 5 lanes x2 compilers pending. Main unchanged, production NO-GO.


## S229-S231 opt-in large array arena and exact native replay

S226-S228 parent 55edc010d3d1beb3465716437593c3f9d52e22c8 tree a306d725cfa1b6c4414e14fe84194bcd1444b2ca, run49349963806 10/10 SUCCESS. S226 original12194 rows x3 modes per runner (oracle+admission) 146328 checks; S227 9327 x4 source variants plus768 coefficient words and49152 basis checks per runner; S228 native split 73164 per runner, three SIMD groups70240 each per runner and closed72192 per runner. All emitted opcode pins fixed point. S228 closed used supplemental seed178 wide corpus, not original seed179; S231 explicitly adds exact seed179 wide2048 rows x4, no rerun of bounded corpus. S229 experimental parser/emitter array limit65536 words, arena524288 words (4MiB) with 8MiB stack prerequisite on hosted Linux; preserve old parser/emitter and test old program bytes, exact bounds and malformed IR. No claim of low-stack safety or production memory policy. Exact S200 Tab28 generated table + original9327-row runtime replay. S230 reproduces four historic S199 machine blocks from STC-generated coefficient bytes and runs original inputs through self-hosted STC emitter (assembly reproduction external; standalone ABI still open). Pending 6 hosted jobs. Main unchanged; no default promotion. Production NO-GO.


## S232 large arena harness contract correction

S229-S231 run49350493198: exact S199 native windows and S179 seed179 full-width 4/4 SUCCESS (74616 +16384 oracle executions). Arena2/2 FAILURE at harness assertion: native bounds rejection correctly returned76, preserving128 preceding output bytes; test expected65 incorrectly. Existing test_array_module.py and test_array_block_facts.py explicitly define runtime bounds exit76. S232 changes only this assertion and scopes workflow to arena; no parser/emitter/algorithm change, no repeated accepted lanes. Full Tab28 original corpus had not run before assertion. Hosted result pending. Main unchanged, production NO-GO.

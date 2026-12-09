# B01 foundation invariants (CPU only)

- Every allocation has a checked element size, maximum capacity, requested count, and ownership. On OOM the prior pointer and capacity remain valid; no partial output is published.
- Dynamic storage must preserve numeric offsets, not borrowed pointers, across growth. Code emission now uses a growable buffer. Existing 256 KiB code policy stays in place until all optimizer budgets are independently reconciled.
- Every rel32 field must be four bytes inside emitted data; destination is at most the current emitted length; signed displacement must fit. No truncation of out-of-range branches. Speculative emitter rollback uses numeric offsets; capacity can be retained.
- IR migration must be staged: enumerate every IMAX-dependent array, sentinel, stack allocation, SSA node bound, graph queue, bitset and fixup budget. Migrate typed storage and index contracts together before raising the IR policy. VMAX is also tied to registers, frame slots and initialized-local bitsets; no blanket constant increase.
- Language semantics must be explicit before adding pointer/heap features: wrapping unsigned arithmetic, checked sizes, defined object lifetime, bounds, alignment and failure propagation; no accidental C UB inherited as language behavior.
- Require GCC/Clang warning-clean unit tests and ASan/UBSan, independent semantic oracle, negative allocation/limit tests, old emitted binary parity for unchanged behavior, and full native tests before acceptance. Preserve frozen performance benchmark criteria. GPU/OCAK and MANTI excluded.

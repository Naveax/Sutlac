# S282 CFG constant subtree compaction

Independent of S281. S280 propagated facts but retained expression instructions. S282 validates the same bounded scalar CFG grammar, evaluates literal-only postfix subtrees with wrapping u64 arithmetic, preserves reads and zero-divisor traps, and relocates all validated branch targets. Unsupported or malformed IR is returned unchanged. Comparisons remain explicit for S274 folding; S275 liveness follows. Default pipeline remains unchanged.

Fifteen generated shards and ten frozen family lanes, GCC and Clang bootstrap (50 jobs); S280 paired control, native checks and negative cases; unchanged IR or both ordinary and clock ELF skip timing. Production NO-GO; MANTI FREEZE.

# Fırın V45 dependent arithmetic recurrence candidate

Accepted V44 parent 0c4e4bdba1f9f32cca1e2c6a2fd32882eee2dd37. Main-only exact u64 recurrence t=(t^key)*literal+i; i++. Keys are literal, proven constant subtree, invariant local or existing LICM result. Four ordered updates, independent counter LEAs, direct state register, fused power-of-two multiply/add LEA, zero multiplier closed form. Strict CFG, distinct state/counter/bound, zero-trip and unsigned wrap. --no-dependency-loop isolates; --no-strength disables. 400 independent oracle cases with inherited V44 suite. Eleven paired raw/TSC workloads, 201 samples. No native or speed acceptance claim pending CI, no claim of general recurrence elimination. Fivefold goal unchanged.

## Initial candidate rejection and repair

Run 47869134236: 2/6 native pass, 4/6 failed inherited V32 code distinction at multiplier 45; benchmark showed 25–33% regressions for 3/45/81. Restrict new pass to zero and 1/2/4/8 fused LEA; all other multipliers retain accepted V44 lowering. No weakening of inherited assertions. New tests explicitly require no code change for rejected multipliers. Five new benchmark workloads dep0/1/2/4/8. Fresh exact-SHA acceptance required; initial evidence is not acceptance.

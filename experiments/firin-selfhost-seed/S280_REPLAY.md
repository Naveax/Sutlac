# S280 native CFG immutable declaration expressions

Parent S279 `3a8306d9c6dc4ae82537905c2575ec457825d042`; previous S277 rule preserved. S277 only retained direct literal declarations across control-flow boundaries. S280 marks declarations with no assignment anywhere in the validated scalar CFG and records a constant fact only when their prefix expression evaluates to a known, nontrapping u64 value. Input-dependent values, mutable locals and modulo-zero expressions remain unknown; malformed IR returns unchanged. Branch targets remain after the declaration prefix. No change to default pipeline.

50 planned lanes: 15 independent generated shards (five semantic modes, three seeds each) and ten historical frozen families, each on GCC/Clang bootstrap. Compare original, S277 and S280; identical optimized IR skips redundant benchmark. Native correctness and speed remain pending hosted results. Production NO-GO; MANTI FREEZE.

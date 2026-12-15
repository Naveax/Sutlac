# S281 early-stop and hybrid modular windows

Parent S280 `73b1df50567e3b381e9bd8a8772dec087955dd6e`. S279 regressed on odd-base families. 25 new pure-STC candidates: affine_multi nested/hybrid, hash1 nested/hybrid, cfg_backedge nested, each radix 4/8/16/32/64. Nested branches skip all higher tests once remaining exponent is zero. Hybrid executes two fixed windows, then a bounded dynamic tail. Hash zero and high-bit operands share one power path; other operands retain exact unrolled recurrence. No change to frozen input, original rivals, or default compiler.

Same-run S278 and S279 controls use identical immutable table geometry. Full-u64 and invalid key tests retained; explicit high-bit hash exponent checks added. 50 planned independent candidate/bootstrap lanes. Source generation arithmetic preflight 12800 checks; native acceptance and performance pending CI. Production NO-GO, MANTI FREEZE.

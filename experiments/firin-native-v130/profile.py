"""Prespecified V130 research candidate; not a production default.
V124 has demonstrated scoped 5x gains; all other experiments stay
separate until exact native and frozen performance gates are verified.
"""
FROZEN_V117=['--auto-v109','--floor-v116-period-adapt12','--gf2-fuse-sparse-v116']
PROFILE=[*FROZEN_V117,'--mod-cycle-v124']
EXPERIMENTS=['--affine-array-v118','--xor-array-v119-sse2','--dual-square-v120',
             '--virtual-cell-v121','--gf2-signed-v123','--cayley-v125',
             '--xor-phase-v126','--ssa-parity-v127','--entry-stack-v129']
FLOOR='--floor-v116-period-adapt12-mask128'
GFNI='--gf2-field-gfni-v122'
ALL=[x if x!=FROZEN_V117[1] else FLOOR for x in PROFILE]+EXPERIMENTS

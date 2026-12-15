# S274 scalar CFG constant branches

S273 exact 4b38be67ce711e14aa99fc61d2e64464cb80dd3d run49520123676 50/50 SUCCESS, 51840 arithmetic +320 frozen oracle=52160; 3520 negatives, 10 frozen unchanged fallback observations, 800 changed generated programs; IR355840->254976 bytes; native rule ELF a8ff351d4441106f33619405024d1e59233e3e01ed865e0146433298b5f43f55. No performance claim.

S274 introduces a separate native scalar CFG pass. Whole input grammar validated before editing. Constant condition folding, queue-based reachability, unreachable block removal, final exit preservation and original->new instruction target mapping. Branches into declaration prefix and non-statement boundaries are rejected. Arrays/functions and unrecognized IR pass unchanged. 20 generated shards x GCC/Clang, five frozen CFG families x GCC/Clang. No global SSA or register allocator acceptance, no default pipeline promotion or speed claim. Hosted pending. Production NO-GO; MANTI frozen.

# S233 historical S174 rejected prefix replay candidate

Parent 3ed0e4504391f0c2ab74136dce1d31f02652d22a, tree 0c38e7b17ffa3a382df54f2bd4d6aab13007f1a1.
S232 run 49350877480: 2/2 SUCCESS. Each runner 9327 Tab28 oracle outputs, 524288 table word matches, 4 collateral, 3 negative parser, 3 negative IR, bounds76, fixed point, 16MiB stack. Cold 4MiB table+IO only; no warm/5x or single executable driver claim.

S233 historical source blobs:
- s174_prefix_probe.c 1822a792e82d16311868c99ed0fcc110977618d4
- s174_prefix_probe.py 6ca6d1b9e1da85bc48e9217a6256b87b4ba2cb2f
- portable fallback xor_s220_floor_replay.stc 189b1377c9b8944c8b2b40c5c58c6938b7369f24

Portable control and five opt-in prefix modes; separate five exact historical opcode blocks. Original 16000 bounded and 2048 full-u64 rows, independent floor oracle, cold randomized diagnostics. Source-level modes are semantic variants, not claims of identical instruction or ABI cost. Native replay requires fixed point and opcode pins. No default promotion, no 5x acceptance. Hosted execution pending. Production NO-GO.

## S234 correction
S233 exact b6b71257ffb0e841390a1d0189cf371f8196c4f5, tree 1cb5c993db722080e3eb890f38817984594bf700, run49356637716: native 2/2 SUCCESS, 180480 original oracle outputs, 5 pinned opcode/ELF identities per runner. Portable 2/2 FAILURE parser65 before execution. P107 parser state21 requires numeric immediate shift operand; S233 used dynamic scale in shr64/shl64. Replace right shift by bounded immediate shift loop and left shift by wrapping multiplication by power-of-two mag. No assertion relaxed. Only failed portable lane scheduled, no repeated native acceptance. Hosted correction pending. Production NO-GO.

S234 exact 43aa6562f96fa71bcb2ca886aba8556cedc7ad35, tree aa135ddec70b40498f07a097e967e7f705562f47, run49357078939 2/2 SUCCESS. Each runner108288 oracle outputs; total216576, distinct18048, portable ELF5856B 6d372c0eac7e9ee304389d2a94a5dcb72c2674d526ffa99873750dae98e04b97. S235 separate candidate uses exact wrapping power-of-two predicate and six bounded immediate shifts for normalization; preserve all six modes and general floor fallback. New exact original corpus plus generated full-u64 edge cases, old S234 as paired timing control only, cold batch timing not frozen rival acceptance. Pending hosted. Production NO-GO.

## S235 accepted; S236 radix division experiment
S235 exact 69d3121af2e6efbb5a46d59753b608120d2a3c7f, tree 721ed04720bbc0ae35e640272cdb025d317a2b1e, run49363748464 2/2 SUCCESS. 156672 oracle outputs each,26112 distinct inputs,2 negative total,2160 raw cold timing samples,0 statistic mismatches. 13 wins107 ties0 losses at +/-3%, geo1.01038; no promotion. S236 separate guarded radix4 (m<=2^62) and radix8 (m<=2^61), per-digit subtraction, original bit loop for remainder/large modulus; all six XOR modes preserved. Independent bigint model 100000 checks; not native. Standalone STC division fixture validates quotient and remainder, rejects invalid mode, zero modulus, quotient overflow; original S174 plus new wide inputs. S235 exact ELF pinned as cold timing control, no external frozen score replacement. Hosted pending. Main unchanged. Production NO-GO.

## S237 correction and radix16
S236 exact 7e4f8b2bab3a57fb412ff1a2a83a1e9f65b4af7c, tree db53a05b726d3f0f2cf36b3603d5075f2ea039df, run49366514992 failed 0/2 at standalone division output equality, before XOR or benchmark acceptance. Both runners compiled identical r4/r8/div ELF pins. Root cause hypothesis independently reproduced in u64 model: for h=UINT64_MAX-1,l=UINT64_MAX,m=UINT64_MAX, old binary loop yields q=1,r=0 instead of q=UINT64_MAX,r=UINT64_MAX-1 because the high limb's carry bit is lost. Standalone repair explicitly tracks carry before shift; XOR source's existing bound m<=2^63 makes that overflow unreachable. Preserve r4/r8 XOR source blobs unchanged. Add guarded radix16 (m<=2^60) and standalone mode4. Independent wrapping bigint model 180000 checks across all three radices and full divisor range, including exact counterexample; native not yet accepted. Add explicit mismatch diagnostics, all previous valid inputs, extra boundary inputs, unchanged negative scope, no weakened assertion. Existing workflow will trigger exactly once on corrected replay; S237 pending. Production NO-GO.

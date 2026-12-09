# Fırın v3 — bounded native leaf functions (research)

Independent .stc compiler, Linux x86-64 direct ELF64. Prior v1/v2 and legacy evo sources are unchanged. C17 remains the bootstrap implementation; generated programs do not invoke another compiler or linker and require no language runtime.

## Function contract

Up to 16 named functions declared before main's declaration prefix, zero to four u64 parameters, one return expression, and end. No recursive or callee-to-callee calls, local declarations inside functions, captures, comparison return values, I/O inside functions, public ABI, or function pointers. Main expressions may nest calls; arguments evaluate once, left-to-right. Wrapping u64 arithmetic and modulo semantics inherit v2; modulo zero exits 75 when evaluated. The verifier rejects unknown/duplicate functions, invalid parameter names, wrong arity, bool arguments or returns, and unsupported bodies.

The private general ABI stores arguments in the caller's reserved slots at rsp+528..559, preserves main local registers, uses a separate callee frame and returns in rax. Main saves live expression registers; spilled values are preserved. Relative native call and ret are generated directly. The fast ABI for exactly two parameters and one pure nontrapping binary operation uses rax/rcx at expression depth zero, without a callee frame. Inline optimization replaces only that verified pattern with the binary operation on already evaluated arguments. No speculative modulo, no duplication of input effects. --no-inline disables the inline path while retaining fast ABI and other optimizations; --no-opt uses the general stack ABI. Limits and safety claims remain bounded; no general CFG or memory-safety proof.

## Reproduce

From this directory:
```sh
python3 test_v3.py
FIRIN_NO_INLINE=1 python3 test_v3.py
FIRIN_NO_OPT=1 python3 test_v3.py
CC=clang python3 test_v3.py
CC=clang FIRIN_NO_INLINE=1 python3 test_v3.py
CC=clang FIRIN_NO_OPT=1 python3 test_v3.py
FIRIN_REPS=7 python3 bench_v3.py
```

The no-inline test invocation runs the inherited v2 suite in normal mode and the new function suite with --no-inline. Benchmark writes raw JSON and disassemblies. The 2026-12-06 local final compiler blob is bc1f4609dbf23757ce5d0414dec8bd5adf1190ed (SHA256 125444dbbf2f009904b41ed928fbaf9eed23985cc8cd0c198d7ee23dee540808). Six GCC/Clang x three mode runs passed 639 inherited + 783 v2 + 276 new cases per run, 10,188 executions total. First stack-only prototype was slow; fast ABI added and all six runs repeated.

## Function benchmark, 2026-12-06

AMD EPYC 9V74 Linux, GCC 14.2 / Clang 17, CPU affinity 0, 20M iterations, seven interleaved samples, five compile samples, two warmups, exact eight-byte I/O/checksum verified on seven input sizes and every sample. Native code disassembly confirms call to the fast entry in --no-inline and no call instruction in the inline variant. Medians in ms:

| Variant | Run | Compile | Bytes |
| --- | ---: | ---: | ---: |
| Fırın v3 inline | 30.504 | 0.785 | 426 |
| Fırın v3 real call | 30.852 | 1.971 | 428 |
| Fırın v3 no-opt | 74.155 | 1.930 | 472 |
| Fırın v2 expression | 30.694 | 1.979 | 456 |
| C GCC inline | 31.094 | 38.128 | 16008 |
| C GCC noinline | 32.477 | 36.451 | 16032 |
| C Clang inline | 33.720 | 48.204 | 16032 |
| C Clang noinline | 31.331 | 45.844 | 16064 |

Checksum: 019282789330fc7f. Raw final JSON SHA256 0994f6c8cf2df3284cb7c2bd4737eef3e00df2d605a27dd34532315a1c6e951b (local evidence archive). Earlier stack-only call median 74.435 ms (11 samples), raw JSON SHA256 be69b30ef63244d5dd481bfb8bcec1eb7ce4aa84c3594e258008c721759e0e6a. Separate rounds, noise and overlapping optimized ranges; no universal speed or strict parity acceptance. The C executables include libc; binary size is not an equivalent hardening/feature comparison. No Rust/Zig v3 call comparison yet. The previous v2 competitor workflow completed on exact 8a09ab9 (run 47336940627); retired as one-shot, old workflow and artifact remain in history. Dedicated native conformance adds v3 on this branch.

Next: strengthen independent IR/CFG validation, then multi-statement functions, explicit call graph / recursion limits, frame layout and target ABI testing. No production merge.

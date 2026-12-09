"""Same-module native before/after differential and raw diagnostic timing."""
import json
import math
import os
import pathlib
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time
from test_bootstrap_slices import MAX,pack,run
from test_function_module import module

ROOT=pathlib.Path(__file__).parent
def stats(xs):
    s=sorted(xs);m=statistics.median(s)
    return {"raw_ns":xs,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],
            "p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(x-m) for x in s)}
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xC0FFEE16)
    vals=[0,1,127,128,2147483647,2147483648,4294967295,4294967296,
          (1<<64)-(1<<31)-1,(1<<64)-(1<<31),MAX-1,MAX]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);emit={};native={}
        for mode in ("baseline","peephole"):
            emit[mode]=t/("emit_"+mode);native[mode]=t/("native_"+mode)
            source="emit_control_module"+("_peephole" if mode=="peephole" else "")
            subprocess.run([cc,ROOT/(source+".stc"),"-o",emit[mode],"--wide-live-alloc"],check=True,timeout=120)
        def build(raw):
            sizes={}
            for mode in emit:
                st,elf=run(emit[mode],raw);assert st==0 and elf[:4]==b"\x7fELF"
                native[mode].write_bytes(elf);native[mode].chmod(0o700);sizes[mode]=len(elf)
            assert sizes["peephole"]<=sizes["baseline"],sizes
            return sizes
        cases=0
        for op in (2,3,4,5):
            for v in vals:
                raw=module([],[(11,0),(1,v),(op,0),(9,0),(1,0),(10,0)])
                sizes=build(raw)
                expected_reduction=16 if v<1<<31 or v>=(1<<64)-(1<<31) else 0
                assert sizes["baseline"]-sizes["peephole"]==16+expected_reduction
                # The final exit literal also becomes an imm32 push.
                for a in (0,MAX,rng.getrandbits(64)):
                    expected=[a+v,a-v,a*v,a^v][op-2]&MAX
                    assert run(native["baseline"],pack(a))==run(native["peephole"],pack(a))==(0,pack(expected))
                    cases+=1
        for op in (12,13,14):
            raw=module([],[(11,0),(11,0),(op,0),(15,7),(1,1),(9,0),(16,9),
                           (1,0),(9,0),(1,0),(10,0)])
            sizes=build(raw);assert sizes["baseline"]-sizes["peephole"]==64
            for a in vals:
                for b in vals:
                    result=int([a<b,a==b,a!=b][op-12])
                    assert run(native["baseline"],pack(a,b))==run(native["peephole"],pack(a,b))==(0,pack(result))
                    cases+=1
        print("MODULE_PEEPHOLE",cases,"boundary native differential PASS",flush=True)
        # Real loop including calls and mutable frame slots. Build once, time process wall.
        source="""fn step(a,b)
return (a+17)^b
end
fn calc(a,n)
let x=a
let i=0
while i<n
set x=step(x,i)
set i=i+1
end
return x
end
write64 calc(input64,input64)
exit 0
"""
        lex,parse=t/"lexer",t/"parser"
        for name,out in [("lexer_program",lex),("parse_control_module",parse)]:
            subprocess.run([cc,ROOT/(name+".stc"),"-o",out,"--wide-live-alloc"],check=True,timeout=120)
        st,tokens=run(lex,pack(len(source),*source.encode()));assert st==0
        st,raw=run(parse,tokens);assert st==0
        sizes=build(raw)
        x=0x123456789abcdef;n=100000;y=x
        for i in range(n):y=((y+17)^i)&MAX
        expected=(0,pack(y));samples={m:[] for m in native}
        for m in native:assert run(native[m],pack(x,n))==expected
        for _ in range(31):
            modes=list(native);rng.shuffle(modes)
            for m in modes:
                start=time.perf_counter_ns()
                actual=run(native[m],pack(x,n));elapsed=time.perf_counter_ns()-start
                assert actual==expected;samples[m].append(elapsed)
        cpu=next((line.split(":",1)[1].strip() for line in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),"unknown")
        print("MODULE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
            "cpu":cpu,"cc":os.environ.get("CC","unknown"),"os":platform.platform(),"iterations":n,
            "bytes":sizes,"runtime":{m:stats(v) for m,v in samples.items()},
            "frozen_acceptance":False},sort_keys=True),flush=True)
if __name__=="__main__":main()

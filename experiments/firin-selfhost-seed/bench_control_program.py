"""Same-host control program diagnostic. Not a frozen rival benchmark."""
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

ROOT=pathlib.Path(__file__).parent
SOURCE="""let n=input64
let x=input64
let i=0
let parity=0
while i<n
if parity==0
set x=x*3+17
set parity=1
else
set x=x^i
set parity=0
end
set i=i+1
end
write64 x
exit 0
"""
def expected(n,x):
    for i in range(n):
        x=(x*3+17)&MAX if i%2==0 else x^i
    return pack(x)
def stats(xs):
    s=sorted(xs);m=statistics.median(s)
    return {"raw_ns":xs,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],
            "p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(x-m) for x in s)}
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xB0912C)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);source=t/"source.stc";source.write_text(SOURCE)
        lexer,parser,emitter=[t/x for x in ("lexer","parser","emitter")]
        for name,out in [("lexer_program",lexer),("parse_control_program",parser),("emit_control_program",emitter)]:
            subprocess.run([cc,ROOT/(name+".stc"),"-o",out,"--wide-live-alloc"],check=True,timeout=120)
        paths={m:t/m for m in ("stage0_scalar","stage0_live","sutlac_pipeline")}
        def build(mode):
            p=paths[mode];p.unlink(missing_ok=True)
            start=time.perf_counter_ns()
            if mode=="sutlac_pipeline":
                raw=SOURCE.encode()
                st,tokens=run(lexer,pack(len(raw),*raw));assert st==0
                st,ir=run(parser,tokens);assert st==0
                st,elf=run(emitter,ir);assert st==0 and elf[:4]==b"\x7fELF"
                p.write_bytes(elf);p.chmod(0o700)
            else:
                flag="--no-opt" if mode=="stage0_scalar" else "--wide-live-alloc"
                subprocess.run([cc,source,"-o",p,flag],check=True,timeout=120)
            return time.perf_counter_ns()-start
        compile={m:[] for m in paths}
        for _ in range(9):
            modes=list(paths);rng.shuffle(modes)
            for m in modes:compile[m].append(build(m))
        n=100000;x=0x123456789abcdef;want=expected(n,x)
        for p in paths.values():
            for q in (0,1,7,64):assert run(p,pack(q,x))==(0,expected(q,x))
            assert run(p,pack(n,x))==(0,want)
        samples={m:[] for m in paths}
        for _ in range(31):
            modes=list(paths);rng.shuffle(modes)
            for m in modes:
                start=time.perf_counter_ns()
                result=run(paths[m],pack(n,x));elapsed=time.perf_counter_ns()-start
                assert result==(0,want)
                samples[m].append(elapsed)
        cpu=next((line.split(":",1)[1].strip() for line in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),"unknown")
        print("CONTROL_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
              "cc":os.environ.get("CC","unknown"),"cpu":cpu,"os":platform.platform(),
              "iterations":n,"compile_scope":"prebuilt compiler components, full process wall",
              "bytes":{m:p.stat().st_size for m,p in paths.items()},
              "compile":{m:stats(v) for m,v in compile.items()},
              "runtime":{m:stats(v) for m,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
if __name__=="__main__":main()

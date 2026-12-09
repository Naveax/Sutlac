"""Rebuilt native bundle holdout: independent oracle, Stage0 differential and raw diagnostics."""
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

def stats(xs):
    s=sorted(xs);m=statistics.median(s)
    return {"raw_ns":xs,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],
            "p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(x-m) for x in s)}

def program(c,modulus):
    return f"""fn mix(a,b)
let x=a+b
return (x%{modulus})^b
end
array cells[64]
let x=input64
let n=input64
let i=0
while i<n
set cells[i%64]=mix(x,i)
set x=shl64(cells[i%64],3)+{c}
if i%7==2
set x=x^cells[(i+63)%64]
end
set i=i+1
end
write64 x
write64 cells[0]
write64 cells[63]
exit 0
"""

def expected(x,n,c,m):
    cells=[0]*64
    for i in range(n):
        cells[i%64]=(((x+i)&MAX)%m)^i
        x=((cells[i%64]<<3)+c)&MAX
        if i%7==2:x^=cells[(i+63)%64]
    return (0,pack(x,cells[0],cells[63]))

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB15C0DE)
    driver=bundle/"sutlac-bootstrap.sh"
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);src=t/"source.stc"
        modes={"stage0_scalar":t/"scalar","stage0_live":t/"live","selfhost":t/"selfhost"}
        def build(mode):
            p=modes[mode];p.unlink(missing_ok=True)
            command=(["/bin/bash",driver,bundle,src,p] if mode=="selfhost" else
                     [cc,src,"-o",p,"--no-opt" if mode=="stage0_scalar" else "--wide-live-alloc"])
            start=time.perf_counter_ns()
            subprocess.run(command,check=True,capture_output=True,timeout=120)
            return time.perf_counter_ns()-start
        cases=0
        for _ in range(36):
            c=rng.getrandbits(64);m=rng.getrandbits(64) or 1
            src.write_text(program(c,m))
            for mode in modes:build(mode)
            for n in (0,1,63,64,65,rng.randrange(66,500)):
                x=rng.getrandbits(64);want=expected(x,n,c,m)
                for p in modes.values():assert run(p,pack(x,n))==want
                cases+=1
        print("BUNDLE_HOLDOUT",36,"programs",cases,"independent inputs",len(modes)*cases,"native executions PASS",flush=True)
        c=0x123456789abcdef;m=1009;x=0xfedcba9876543210;n=100000
        src.write_text(program(c,m))
        timings={k:[] for k in modes}
        for _ in range(9):
            order=list(modes);rng.shuffle(order)
            for mode in order:timings[mode].append(build(mode))
        want=expected(x,n,c,m)
        runs={k:[] for k in modes}
        for p in modes.values():assert run(p,pack(x,n))==want
        for _ in range(31):
            order=list(modes);rng.shuffle(order)
            for mode in order:
                start=time.perf_counter_ns()
                actual=run(modes[mode],pack(x,n))
                elapsed=time.perf_counter_ns()-start
                assert actual==want;runs[mode].append(elapsed)
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        print("BUNDLE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
            "cc":os.environ.get("CC","unknown"),"cpu":cpu,"os":platform.platform(),"iterations":n,
            "compile_scope":"complete CLI including component verification, staging, framing and publication",
            "bytes":{k:p.stat().st_size for k,p in modes.items()},
            "compile":{k:stats(v) for k,v in timings.items()},
            "runtime":{k:stats(v) for k,v in runs.items()},
            "frozen_acceptance":False},sort_keys=True),flush=True)
if __name__=="__main__":main()

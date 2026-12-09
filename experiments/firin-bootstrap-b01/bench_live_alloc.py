"""Same-host diagnostic for wide allocation; not the frozen five-rival suite."""
import json
import math
import os
import pathlib
import platform
import random
import statistics
import struct
import subprocess
import sys
import tempfile
import time

MASK=(1<<64)-1
MODES={"scalar":"--no-opt","cache":"--wide-reg-cache","live":"--wide-live-alloc"}
SOURCE=("let n=input64\nlet i=0\nlet x=input64\n"+
        "".join(f"let v{k}=0\n" for k in range(28))+
        "while i<n\n"+
        "".join(f"set v{k}=x+{k+1}\nset x=v{k}*3\n" for k in range(28))+
        "set i=i+1\nend\nwrite64 x\nexit 0\n")
def oracle(n,x):
    a,b=1,0
    for k in range(28):
        a=a*3&MASK;b=(b+k+1)*3&MASK
    while n:
        if n&1:x=(a*x+b)&MASK
        a,b=a*a&MASK,(a*b+b)&MASK
        n>>=1
    return struct.pack("<Q",x)
def stats(samples):
    s=sorted(samples);m=statistics.median(s)
    return {"raw_ns":samples,"median_ns":m,
            "p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],
            "mad_ns":statistics.median(abs(x-m) for x in s)}
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xF1A1)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);source=t/"bench.stc";source.write_text(SOURCE)
        exes={m:t/m for m in MODES};compile_times={m:[] for m in MODES}
        def build(mode):
            p=exes[mode];p.unlink(missing_ok=True)
            start=time.perf_counter_ns()
            q=subprocess.run([cc,source,"-o",p,MODES[mode]],capture_output=True,timeout=120)
            elapsed=time.perf_counter_ns()-start
            assert q.returncode==0,q.stderr
            return elapsed
        for _ in range(9):
            order=list(MODES);rng.shuffle(order)
            for mode in order:compile_times[mode].append(build(mode))
        def run(mode,n,x):
            start=time.perf_counter_ns()
            q=subprocess.run([exes[mode]],input=struct.pack("<QQ",n,x),capture_output=True,timeout=10)
            elapsed=time.perf_counter_ns()-start
            assert (q.returncode,q.stdout,q.stderr)==(0,oracle(n,x),b""),(mode,n,x)
            return elapsed
        for mode in MODES:
            for n in (0,1,2,7):run(mode,n,123)
        n=100000;x=123
        for mode in MODES:run(mode,n,x)
        runtime={m:[] for m in MODES}
        for _ in range(31):
            order=list(MODES);rng.shuffle(order)
            for mode in order:runtime[mode].append(run(mode,n,x))
        cpu=next((x.split(":",1)[1].strip() for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),"unknown")
        print("LIVE_ALLOC_DIAGNOSTIC",json.dumps({
            "sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
            "cpu":cpu,"os":platform.platform(),"iterations":n,"updates_per_iteration":28,
            "flags":MODES,"bytes":{m:p.stat().st_size for m,p in exes.items()},
            "compile":{m:stats(v) for m,v in compile_times.items()},
            "python_process_wall":{m:stats(v) for m,v in runtime.items()},
            "frozen_acceptance":False},sort_keys=True),flush=True)
if __name__=="__main__":main()

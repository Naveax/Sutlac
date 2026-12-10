"""Exact union of two accepted optimization paths; no default promotion."""
import hashlib
import json
import os
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
import time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import program,expected,stats
from test_bootstrap_callee_registers import source as call_source,oracle as call_oracle
from test_bootstrap_combined import hybrid,hybrid_oracle
ROOT=pathlib.Path(__file__).parent

def loop(q,a,b):
    return f"""let x=input64
let n=input64
let i=0
while i<n
set x=x*{q}
set x=x+{a}
set x=x^{b}
set i=i+1
end
write64 x
exit 0
"""
def oracle(x,n,q,a,b):
    for _ in range(n):x=(((x*q+a)&MAX)^b)
    return 0,pack(x)

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1228)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    names=("strength","main_update","strength_update")
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(src):
            raw=src if isinstance(src,bytes) else src.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tokens);assert st==0
            return data
        def build(e,data,out):
            st,elf=run(e,data);assert st==0 and elf[:4]==b"\x7fELF"
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        emit={}
        for name in names:
            out=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,
                            ROOT/("emit_bootstrap_"+name+".stc"),out],check=True,timeout=65)
            emit[name]=out
        src=ROOT/"emit_bootstrap_strength_update.stc"
        cseed=t/"cseed";s2=t/"s2";s3=t/"s3"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes())
        a=build(emit["strength_update"],own,s2);b=build(s2,own,s3)
        assert a==b and run(cseed,own)==(0,a)
        print("STRENGTH_UPDATE_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in names}
        def binaries(data):
            elfs={k:build(s3 if k=="strength_update" else emit[k],data,paths[k]) for k in names}
            for e in (emit["strength_update"],s2,cseed):assert run(e,data)==(0,elfs["strength_update"])
            assert len(elfs["strength_update"])<=min(len(elfs[k]) for k in names[:2])
            return elfs
        vals=[0,1,3,7,8,127,128,1<<31,1<<63,MAX,MAX-127,MAX-128]
        cases=0
        for _ in range(80):
            q=rng.choice(vals);a=rng.choice(vals);b=rng.choice(vals)
            binaries(ir(loop(q,a,b)))
            for n in (0,1,2,17,rng.randrange(18,200)):
                x=rng.getrandbits(64);want=oracle(x,n,q,a,b)
                for p in paths.values():assert run(p,pack(x,n))==want
                cases+=1
        for _ in range(30):
            c=rng.getrandbits(64);m=rng.choice([3,64,1009,MAX])
            x=rng.getrandbits(64);n=rng.randrange(150)
            for src,want in ((program(c,m),expected(x,n,c,m)),(hybrid(c,m),hybrid_oracle(x,n,c,m)),(call_source(c),call_oracle(x,n,c))):
                binaries(ir(src))
                for p in paths.values():assert run(p,pack(x,n))==want
                cases+=1
        print("STRENGTH_UPDATE_HOLDOUT",cases,"three-backend cases PASS",flush=True)
        x=0xfedcba9876543210;n=100000;c=0x123456789abcdef
        suites=[("combined_loop",loop(8,17,255),oracle(x,n,8,17,255)),
                ("mixed",program(c,1009),expected(x,n,c,1009)),
                ("nested_calls",call_source(c),call_oracle(x,n,c)),
                ("hybrid",hybrid(c,1009),hybrid_oracle(x,n,c,1009))]
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        for label,src,want in suites:
            elfs=binaries(ir(src));samples={k:[] for k in names}
            for _ in range(31):
                order=list(names);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns()
                    actual=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("STRENGTH_UPDATE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"cpu":cpu,"workload":label,"iterations":n,
                "bytes":{k:len(v) for k,v in elfs.items()},"runtime":{k:stats(v) for k,v in samples.items()},
                "frozen_acceptance":False},sort_keys=True),flush=True)
    print("AUTO_SELECTION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

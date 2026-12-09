"""Callee-save native homes: self-rebuild, nested frame oracle, diagnostic.
The accepted main-register emitter stays the reference."""
import hashlib
import json
import os
import pathlib
import platform
import random
import struct
import subprocess
import sys
import tempfile
import time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats

ROOT=pathlib.Path(__file__).parent
def source(c):
    return f"""fn step(a,b)
let x=a
let y=b
let z=0
while z<8
set x=x*3+y+{c}
set y=y^x
set z=z+1
end
return x+y
end
fn outer(a,n)
let x=a
let i=0
let carry=7
while i<n
set carry=carry+i
set x=step(x,carry)+carry
set i=i+1
end
return x+carry
end
let x=input64
let n=input64
let y=x+17
write64 outer(x,n)+y
write64 x+y
exit 0
"""
def oracle(x,n,c):
    y=(x+17)&MAX
    a=x
    carry=7
    for i in range(n):
        carry=(carry+i)&MAX
        b=carry
        for _ in range(8):
            a=(a*3+b+c)&MAX
            b^=a
        a=(a+b+carry)&MAX
    return (0,pack((a+carry+y)&MAX,(x+y)&MAX))

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xCA11EE)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(src):
            raw=src if isinstance(src,bytes) else src.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tokens);assert st==0,(st,raw[:100])
            return data
        def build(emitter,data,out):
            st,elf=run(emitter,data)
            assert st==0 and elf[:4]==b"\x7fELF",(emitter,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        emit={}
        for mode in ("registers","callee_registers"):
            emit[mode]=t/mode
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,
                            ROOT/("emit_bootstrap_"+mode+".stc"),emit[mode]],check=True,timeout=65)
        src=ROOT/"emit_bootstrap_callee_registers.stc"
        cseed=t/"cseed"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes())
        s2,s3=t/"stage2",t/"stage3"
        a=build(emit["callee_registers"],own,s2)
        b=build(s2,own,s3)
        assert a==b and run(cseed,own)==(0,a)
        print("CALLEE_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in emit}
        def binaries(data):
            a=build(emit["registers"],data,paths["registers"])
            b=build(s3,data,paths["callee_registers"])
            assert run(emit["callee_registers"],data)==run(s2,data)==run(cseed,data)==(0,b)
            return a,b
        def check(src,inputs,want):
            a,b=binaries(ir(src))
            for p in paths.values():assert run(p,pack(*inputs))==want,(src[:100],inputs,p,want)
            return a,b
        # Deliberately force zero, one, two and three allocated homes.
        for k in range(4):
            decl="".join(f"let v{i}=a+{i}\n" for i in range(k))
            update="".join(f"set v{i}=v{i}+1\n" for i in range(k))
            ret="+".join(["a"]+[f"v{i}" for i in range(k)])
            src=f"fn f(a)\n{decl}{update}return {ret}\nend\nwrite64 f(17)\nexit 0\n"
            a,b=check(src,[],(0,pack(17+sum(18+i for i in range(k)))))
            assert len(b)-len(a)==(16*k+8 if k else 0),(k,len(a),len(b))
            for j in range(k):
                push=bytes([0x41,0x55+j])+b"\x90"*6
                pop=bytes([0x41,0x5d+j])+b"\x90"*6
                assert push in b and pop in b
            if k==0:assert a==b
        good=[
            ("fn f(a)\nlet x=a\nset x=x+1\nreturn x\nend\nlet x=input64\nwrite64 x+f(x)\nwrite64 x\nexit 0\n",[MAX],(0,pack(MAX,MAX))),
            ("fn leaf(a)\nlet x=a\nset x=x*3\nreturn x\nend\nfn mid(a)\nlet x=a\nlet y=7\nset x=leaf(x)+y\nset y=y+x\nreturn x+y\nend\nlet x=11\nlet y=13\nlet z=17\nwrite64 x+mid(x)+y+z\nwrite64 x+y+z\nexit 0\n",[],(0,pack(128,41))),
            ("fn f(a)\nlet x=a\nif x<7\nset x=x+1\nelse\nset x=x*2\nend\nreturn x\nend\nwrite64 f(input64)\nexit 0\n",[9],(0,pack(18))),
            ("fn f(a)\nlet x=a\nwhile x<8\nset x=x+1\nif x==3\ncontinue\nend\nif x==6\nbreak\nend\nend\nreturn x\nend\nwrite64 f(0)\nexit 0\n",[],(0,pack(6))),
            ("fn f(a)\nlet x=a\nset x=x%8\nreturn x\nend\narray ar[2]\nlet x=MAXVAL\nset ar[1]=f(x)\nwrite64 ar[1]+x\nexit 0\n".replace("MAXVAL",str(MAX)),[],(0,pack(6))),
        ]
        for src,inputs,want in good:check(src,inputs,want)
        cases=4+len(good)
        for _ in range(65):
            c=rng.getrandbits(64)
            src=source(c)
            binaries(ir(src))
            for n in (0,1,2,17,rng.randrange(3,100)):
                x=rng.getrandbits(64);want=oracle(x,n,c)
                for p in paths.values():assert run(p,pack(x,n))==want
                cases+=1
        bad=[
            framed([],[(0,[(1,0),(7,0),(16,0),(1,1),(18,0)])],[(1,0),(10,0)]),
            framed([],[(1,[(1,1),(8,0),(1,0),(18,0)])],[(1,0),(10,0)]),
            framed([],[(0,[(6,64),(18,0)])],[(1,0),(10,0)]),
            framed([],[(0,[(1,0),(17,0),(18,0)])],[(1,0),(10,0)]),
            framed([],[(0,[(1,0),(7,0),(1,1),(7,2),(1,0),(18,0)])],[(1,0),(10,0)]),
            framed([],[(0,[(1,0),(7,0),(1,0),(18,0)])],[(16,0),(1,0),(10,0)]),
        ]
        for raw in bad:
            for p in (emit["registers"],emit["callee_registers"],cseed,s2,s3):
                assert run(p,raw)==(65,b"")
        print("CALLEE_HOLDOUT",cases,"paired native cases",len(bad),"malformed rejects PASS",flush=True)
        c=0x123456789abcdef;x=0xfedcba9876543210;n=100000
        a,b=binaries(ir(source(c)));want=oracle(x,n,c)
        samples={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns()
                actual=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                assert actual==want;samples[k].append(elapsed)
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        print("CALLEE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
            "cc":os.environ.get("CC","unknown"),"cpu":cpu,"os":platform.platform(),
            "iterations":n,"bytes":{"registers":len(a),"callee_registers":len(b)},
            "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_CFG_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

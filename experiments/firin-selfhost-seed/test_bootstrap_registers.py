"""Experimental register homes and constant remainder fusion, self-rebuilt.

The already accepted bundle is the recovery/reference compiler. Never
modify its hashes or its executable files.
"""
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
from test_bootstrap_bundle_regression import expected,program,stats

ROOT=pathlib.Path(__file__).parent
SOURCE=ROOT/"emit_bootstrap_registers.stc"

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB12021)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        reference=bundle/"emit_bootstrap_module"
        seed=t/"seed";stage2=t/"opt2";stage3=t/"opt3";cseed=t/"cseed"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,SOURCE,seed],check=True,timeout=65)
        subprocess.run([cc,SOURCE,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(src):
            raw=src if isinstance(src,bytes) else src.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0,(st,raw[:100])
            st,code=run(parse,tokens);assert st==0,(st,raw[:100])
            return code
        def build(compiler,code,out):
            st,elf=run(compiler,code)
            assert st==0 and elf[:4]==b"\x7fELF",(compiler,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        own=ir(SOURCE.read_bytes())
        elf2=build(seed,own,stage2)
        elf3=build(stage2,own,stage3)
        assert elf2==elf3
        assert run(cseed,own)==(0,elf2)
        print("REGISTER_BOOTSTRAP",len(elf2),hashlib.sha256(elf2).hexdigest(),
              "optimized emitter Stage2/3 byte-identical PASS",flush=True)
        native={"reference":t/"base","optimized":t/"opt"}
        def binaries(code):
            old=build(reference,code,native["reference"])
            new=build(stage3,code,native["optimized"])
            assert run(seed,code)==run(stage2,code)==run(cseed,code)==(0,new)
            assert len(new)<=len(old)
            return len(old),len(new),new
        def check(code,values,want):
            sizes=binaries(code)
            for p in native.values():
                assert run(p,pack(*values))==want,(values,want,p)
            return sizes
        rem_cases=0
        divisors=[0,1,2,4,8,64,127,128,129,255,256,257,
                  (1<<31)-1,1<<31,(1<<31)+1,1<<32,1<<63,MAX]
        divisors+= [1<<i for i in range(32)]
        for q in divisors:
            code=framed([],[],[(11,0),(1,q),(24,0),(9,0),(1,0),(10,0)])
            sizes=binaries(code)
            fused=q>0 and q<=1<<31 and q&(q-1)==0
            reduction=(32 if q<1<<31 else 48) if fused else 0
            assert sizes[0]-sizes[1]==reduction,(q,sizes[:2])
            for x in (0,1,MAX,1<<63,rng.getrandbits(64)):
                want=(0,pack(x%q)) if q else (75,b"")
                for p in native.values():assert run(p,pack(x))==want
                rem_cases+=1
        # Dynamic divisor and previous literal in a different expression/body
        # must never be mistaken for a constant divisor.
        for a,b in [(MAX,0),(MAX,7),(MAX,64),(0,MAX)]:
            code=framed([],[],[(11,0),(11,0),(24,0),(9,0),(1,0),(10,0)])
            x,y,_=check(code,[a,b],(0,pack(a%b)) if b else (75,b""))
            assert x==y
            rem_cases+=1
        print("REGISTER_MODULO",rem_cases,"native differential cases PASS",flush=True)
        good=[
            ("fn f(a)\nlet x=a\nset x=x%8\nreturn x\nend\nlet x=input64\nlet y=input64\nlet z=input64\nwrite64 x+f(y)+z\nwrite64 x+y+z\nexit 0\n",
             [MAX,11,5],(0,pack(7,15))),
            ("array a[64]\nlet x=1\nlet y=2\nlet z=3\nlet i=0\nwhile i<64\nset a[i%64]=x+y+z\nset x=x+1\nset y=y+2\nset z=z+3\nset i=i+1\nend\nwrite64 a[63]\nwrite64 x+y+z+i\nexit 0\n",
             [],(0,pack(384,454))),
            ("let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nwrite64 a+b+c+d\nset d=a+b+c\nwrite64 d\nexit 0\n",
             [MAX,2,3,4],(0,pack(8,4))),
            ("let x=input64\nif x<1\nset x=3\nelse\nset x=x+1\nend\nwrite64 x%1\nwrite64 x\nexit 0\n",
             [MAX],(0,pack(0,0))),
            ("fn f(a,b)\nlet x=a%b\nreturn x\nend\nlet x=input64\nwrite64 x\nwrite64 f(x,0)\nexit 0\n",
             [17],(75,pack(17))),
        ]
        for _ in range(40):
            c=rng.getrandbits(64);m=rng.choice([1,2,64,256,1009,MAX])
            x=rng.getrandbits(64);n=rng.randrange(150)
            good.append((program(c,m),[x,n],expected(x,n,c,m)))
        for src,values,want in good:check(ir(src),values,want)
        # Force actual register opcodes on a small known source, not only behavior.
        _,_,elf=check(ir("let a=1\nlet b=2\nlet c=3\nwrite64 a+b+c\nwrite64 a+b+c\nexit 0\n"),[],(0,pack(6,6)))
        for i in range(3):
            assert bytes([0x41,0x55+i])+b"\x90"*6 in elf
            assert bytes([0x41,0x5d+i])+b"\x90"*6 in elf
        bad=[
            framed([],[],[(1,0),(24,0),(10,0)]),
            framed([],[],[(1,0),(1,4),(24,1),(10,0)]),
            framed([],[],[(1,0),(1,4),(24,0),(16,1),(1,0),(10,0)]),
            framed([],[],[(1,1),(7,0),(16,0),(1,0),(10,0)]),
            framed([],[],[(6,64),(10,0)]),
            framed([],[],[(1,0),(7,0),(1,2),(8,1),(1,0),(10,0)]),
            framed([],[(0,[(1,0),(17,0),(18,0)])],[(1,0),(10,0)]),
        ]
        for raw in bad:
            for p in (reference,seed,stage2,stage3,cseed):assert run(p,raw)==(65,b"")
        print("REGISTER_HOLDOUT",len(good)+1,"native programs",len(bad),"malformed IR rejects PASS",flush=True)
        # Measure same module, same host, same compiler component protocol.
        for label,m in [("mixed_1009",1009),("power2_256",256)]:
            c=0x123456789abcdef;x=0xfedcba9876543210;n=100000
            code=ir(program(c,m));sizes=binaries(code);want=expected(x,n,c,m)
            times={k:[] for k in native}
            for p in native.values():assert run(p,pack(x,n))==want
            for _ in range(31):
                modes=list(native);rng.shuffle(modes)
                for mode in modes:
                    start=time.perf_counter_ns()
                    actual=run(native[mode],pack(x,n));elapsed=time.perf_counter_ns()-start
                    assert actual==want;times[mode].append(elapsed)
            cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
            print("REGISTER_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"cpu":cpu,"os":platform.platform(),
                "workload":label,"iterations":n,"bytes":dict(zip(native,sizes[:2])),
                "runtime":{k:stats(v) for k,v in times.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_REGISTER_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

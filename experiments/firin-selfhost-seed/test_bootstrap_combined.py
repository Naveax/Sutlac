"""Independent combined optimizer and immediate fusion gate.
No default selector or performance acceptance inferred from correctness."""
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
from test_bootstrap_bundle_regression import program,expected,stats
from test_bootstrap_callee_registers import source as call_source,oracle as call_oracle

ROOT=pathlib.Path(__file__).parent
def hybrid(c,m):
    return f"""fn step(a,b)
let x=a
let y=b
let i=0
while i<5
set x=(x+y+{c})%{m}
set y=(y^x)+i
set i=i+1
end
return x+y
end
let x=input64
let n=input64
let i=0
while i<n
set x=step(x,i)+7
set i=i+1
end
write64 x
exit 0
"""
def hybrid_oracle(x,n,c,m):
    for i in range(n):
        y=i
        for j in range(5):
            x=((x+y+c)&MAX)%m
            y=((y^x)+j)&MAX
        x=(x+y+7)&MAX
    return 0,pack(x)

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1224)
    names=("reciprocal","callee_registers","combined","immediate")
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(s):
            raw=s if isinstance(s,bytes) else s.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0,(st,raw[:100])
            st,code=run(parse,tokens);assert st==0,(st,raw[:100])
            return code
        def build(emitter,data,out):
            st,elf=run(emitter,data)
            assert st==0 and elf[:4]==b"\x7fELF",(emitter,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        emit={};variants={}
        for name in names:
            src=ROOT/("emit_bootstrap_"+name+".stc")
            seed=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,seed],check=True,timeout=65)
            emit[name]=seed
            if name in ("combined","immediate"):
                cseed=t/(name+"_cseed");s2=t/(name+"_s2");s3=t/(name+"_s3")
                subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
                own=ir(src.read_bytes())
                a=build(seed,own,s2);b=build(s2,own,s3)
                assert a==b and run(cseed,own)==(0,a)
                print("COMBINED_BOOTSTRAP",name,len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
                emit[name]=s3;variants[name]=(seed,cseed,s2)
        paths={k:t/("native_"+k) for k in names}
        def binaries(data):
            result={k:build(emit[k],data,paths[k]) for k in names}
            for k,other in variants.items():
                for p in other:assert run(p,data)==(0,result[k])
            return result
        def check(data,values,want):
            results=binaries(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return results
        cases=0
        vals=[0,1,2,127,128,(1<<31)-1,1<<31,(1<<32)-1,1<<32,
              (1<<64)-(1<<31)-1,(1<<64)-(1<<31),MAX-1,MAX]
        for op,modrm in [(2,4),(3,44),(5,52)]:
            for q in vals+[rng.getrandbits(64) for _ in range(40)]:
                code=framed([],[],[(11,0),(1,q),(op,0),(9,0),(1,0),(10,0)])
                elf=binaries(code)
                admitted=q<1<<31 or q>=(1<<64)-(1<<31)
                if admitted:
                    assert len(elf["reciprocal"])-len(elf["immediate"])==8
                    assert bytes([0x48,0x81,modrm,0x24])+struct.pack("<I",q&0xffffffff) in elf["immediate"]
                else:assert elf["reciprocal"]==elf["immediate"]
                for x in (0,1,MAX,rng.getrandbits(64)):
                    want=(0,pack({2:x+q,3:x-q,5:x^q}[op]&MAX))
                    for p in paths.values():assert run(p,pack(x))==want
                    cases+=1
        print("IMMEDIATE_BOUNDARY",cases,"four-backend native cases PASS",flush=True)
        for _ in range(60):
            c=rng.getrandbits(64);m=rng.choice([3,7,64,256,1009,(1<<31)-1,MAX])
            data=ir(hybrid(c,m))
            binaries(data)
            for n in (0,1,2,17,rng.randrange(18,100)):
                x=rng.getrandbits(64);want=hybrid_oracle(x,n,c,m)
                for p in paths.values():assert run(p,pack(x,n))==want
        good=[
            ("write64 input64+input64\nexit 0\n",[MAX,2],(0,pack(1))),
            ("write64 input64-0\nwrite64 input64^18446744073709551615\nexit 0\n",[9,MAX],(0,pack(9,0))),
            ("write64 17\nwrite64 input64+1\nexit 0\n",[],(74,pack(17))),
            ("write64 17\nwrite64 input64%0+1\nexit 0\n",[MAX],(75,pack(17))),
            ("fn f(a)\nlet x=a\nset x=x%1009\nset x=x+1\nreturn x\nend\nlet x=input64\nwrite64 x+f(x)\nwrite64 x\nexit 0\n",[MAX],(0,pack(MAX%1009,MAX))),
            ("let x=0\nwhile x<20\nset x=x+1\nif x==4\ncontinue\nend\nif x==9\nbreak\nend\nend\nwrite64 x-1\nexit 0\n",[],(0,pack(8))),
        ]
        for s,v,w in good:check(ir(s),v,w)
        bad=[
            framed([],[],[(1,1),(2,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(3,1),(10,0)]),
            framed([],[],[(16,2),(1,1),(1,2),(5,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(2,0),(16,1),(1,0),(10,0)]),
            framed([],[(1,[(1,1),(8,0),(1,0),(18,0)])],[(1,0),(10,0)]),
            framed([],[(0,[(1,0),(7,0),(16,0),(1,1),(18,0)])],[(1,0),(10,0)]),
            framed([],[],[(1,0),(1,3),(24,1),(10,0)]),
        ]
        for raw in bad:
            for p in [*emit.values(),*(p for group in variants.values() for p in group)]:
                assert run(p,raw)==(65,b"")
        print("COMBINED_HOLDOUT",306,"four-backend native cases",len(bad),"malformed rejects PASS",flush=True)
        c=0x123456789abcdef;x=0xfedcba9876543210;n=100000
        suites=[("mixed",program(c,1009),expected(x,n,c,1009)),
                ("nested_calls",call_source(c),call_oracle(x,n,c)),
                ("hybrid",hybrid(c,1009),hybrid_oracle(x,n,c,1009))]
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        for label,s,want in suites:
            elf=binaries(ir(s));samples={k:[] for k in names}
            for _ in range(31):
                order=list(names);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns()
                    result=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                    assert result==want;samples[k].append(elapsed)
            print("COMBINED_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"cpu":cpu,"os":platform.platform(),
                "workload":label,"iterations":n,"bytes":{k:len(v) for k,v in elf.items()},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("AUTO_SELECTION NOT_RUN; GENERAL_CFG_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

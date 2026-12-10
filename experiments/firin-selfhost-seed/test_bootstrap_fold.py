"""Module-level constant subtree folding: independent oracle and native self-rebuild."""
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
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats

ROOT=pathlib.Path(__file__).parent

def value(op,a,b):
    if op==2:return (a+b)&MAX
    if op==3:return (a-b)&MAX
    if op==4:return (a*b)&MAX
    if op==5:return a^b
    if op==24:return a%b
    raise AssertionError(op)

def literal_size(x):
    return 8 if x<1<<31 or x>=(1<<64)-(1<<31) else 24

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1227)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(s):
            raw=s if isinstance(s,bytes) else s.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0,(st,raw[:100])
            st,data=run(parse,tokens);assert st==0,(st,raw[:100])
            return data
        def build(e,data,out):
            st,elf=run(e,data);assert st==0 and elf[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        emit={}
        for name in ("strength","fold"):
            src=ROOT/("emit_bootstrap_"+name+".stc");out=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,out],check=True,timeout=65)
            emit[name]=out
        src=ROOT/"emit_bootstrap_fold.stc";cseed=t/"cseed"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3"
        a=build(emit["fold"],own,s2);b=build(s2,own,s3)
        assert a==b and run(cseed,own)==(0,a)
        print("FOLD_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in emit}
        def binaries(data):
            a=build(emit["strength"],data,paths["strength"])
            b=build(s3,data,paths["fold"])
            for e in (emit["fold"],cseed,s2):assert run(e,data)==(0,b)
            return a,b
        def check(data,values,want):
            a,b=binaries(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return a,b
        vals=[0,1,2,127,128,(1<<31)-1,1<<31,(1<<32)-1,1<<32,
              1<<63,(1<<64)-(1<<31)-1,(1<<64)-(1<<31),MAX-1,MAX]
        cases=0
        for op in (2,3,4,5,24):
            for x in vals:
                for y in vals:
                    data=framed([],[],[(1,x),(1,y),(op,0),(9,0),(1,0),(10,0)])
                    if op==24 and y==0:
                        a,b=check(data,[],(75,b""));assert a==b
                    else:
                        result=value(op,x,y)
                        a,b=check(data,[],(0,pack(result)))
                        want=framed([],[],[(1,result),(9,0),(1,0),(10,0)])
                        assert run(emit["strength"],want)==(0,b),(op,x,y)
                    cases+=1
        print("FOLD_BOUNDARY",cases,"paired native cases PASS",flush=True)
        def tree(depth):
            if not depth or rng.randrange(4)==0:
                n=rng.choice(vals+[rng.getrandbits(64)])
                return [(1,n)],n
            a,x=tree(depth-1);b,y=tree(depth-1);op=rng.choice((2,3,4,5,24))
            if op==24 and y==0:op=5
            return a+b+[(op,0)],value(op,x,y)
        trees=0
        for _ in range(180):
            ops,x=tree(7);tail=[(9,0),(1,0),(10,0)]
            a,b=check(framed([],[],ops+tail),[],(0,pack(x)))
            assert run(emit["strength"],framed([],[],[(1,x)]+tail))==(0,b)
            # A runtime value below a pure subtree must stay intact.
            a,b=check(framed([],[],[(11,0)]+ops+[(2,0)]+tail),[MAX],(0,pack((x+MAX)&MAX)))
            trees+=2
        # Maximum admitted IR and bounded depth. Linear folding should
        # not require walking or clearing the complete subtree repeatedly.
        ops=[(1,7)]+[(1,3),(2,0)]*4093
        tail=[(9,0),(1,0),(10,0)]
        assert len(ops+tail)<=8191
        _,b=check(framed([],[],ops+tail),[],(0,pack(7+4093*3)))
        assert run(emit["strength"],framed([],[],[(1,7+4093*3)]+tail))==(0,b)
        print("FOLD_TREES",trees,"tree cases, maximum IR",len(ops+tail),"PASS",flush=True)
        good=[
            ("write64 input64+(3*7+9)\nexit 0\n",[MAX],(0,pack(29))),
            ("write64 7\nwrite64 (2+3)%(7-7)\nexit 0\n",[],(75,pack(7))),
            ("write64 7\nwrite64 (input64*0)+(2+3)\nexit 0\n",[],(74,pack(7))),
            ("write64 7\nwrite64 (1%0)*0+(3+4)\nexit 0\n",[],(75,pack(7))),
            ("array a[2]\nwrite64 a[2]*(1-1)\nexit 0\n",[],(76,b"")),
            ("fn f(a)\nreturn a+(3*7-2)\nend\nwrite64 f(input64)\nexit 0\n",[MAX],(0,pack(18))),
            ("let x=0\nlet i=0\nwhile i<3*7\nset x=x+(7*11+1)\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(1638))),
            ("let x=input64\nif x<2*3\nset x=(7+2)*(5-1)\nelse\nset x=9*9\nend\nwrite64 x\nexit 0\n",[5],(0,pack(36))),
            ("let x=input64\nif x<2*3\nset x=(7+2)*(5-1)\nelse\nset x=9*9\nend\nwrite64 x\nexit 0\n",[6],(0,pack(81))),
            ("fn f(a,b)\nreturn a+b+(8*8)\nend\nwrite64 f(1+2,input64)+9*9\nexit 0\n",[7],(0,pack(155))),
        ]
        for s,v,w in good:check(ir(s),v,w)
        bad=[
            framed([],[],[(1,1),(2,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(4,1),(10,0)]),
            framed([],[],[(16,2),(1,1),(1,2),(4,0),(10,0)]),
            framed([],[],[(16,3),(1,1),(1,2),(4,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(24,1),(10,0)]),
            framed([],[(0,[(1,1),(1,2),(2,0),(18,1)])],[(1,0),(10,0)]),
        ]
        for raw in bad:
            for e in [*emit.values(),s2,s3,cseed]:assert run(e,raw)==(65,b"")
        print("FOLD_HOLDOUT",len(good),"programs",len(bad),"malformed rejects PASS",flush=True)
        x=0xfedcba9876543210;n=100000
        src="let x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x=x+((17*19+31)^(127*13))\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        a,b=binaries(ir(src));want=(0,pack((x+n*((17*19+31)^(127*13)))&MAX))
        samples={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns()
                actual=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                assert actual==want;samples[k].append(elapsed)
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        print("FOLD_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
            "cc":os.environ.get("CC","unknown"),"cpu":cpu,"iterations":n,
            "bytes":{"strength":len(a),"fold":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},
            "frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_SSA NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

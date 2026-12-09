"""Exact reciprocal reduction, independent big-integer oracle and native rebuild."""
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
from test_bootstrap_bundle_regression import program,expected,stats

ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1222)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        lex,parse=[bundle/n for n in ("lexer_bootstrap","parse_bootstrap_module")]
        def ir(source):
            if isinstance(source,str):source=source.encode()
            st,tokens=run(lex,pack(len(source),*source));assert st==0
            st,data=run(parse,tokens);assert st==0
            return data
        def build(emitter,data,out):
            st,elf=run(emitter,data);assert st==0 and elf[:4]==b"\x7fELF",(emitter,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        paths={}
        for name in ("registers","reciprocal"):
            src=ROOT/("emit_bootstrap_"+name+".stc")
            paths[name]=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,paths[name]],check=True,timeout=65)
        src=ROOT/"emit_bootstrap_reciprocal.stc"
        cseed=t/"cseed"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes())
        s2,s3=t/"stage2",t/"stage3"
        e2=build(paths["reciprocal"],own,s2)
        e3=build(s2,own,s3)
        assert e2==e3 and run(cseed,own)==(0,e2)
        print("RECIPROCAL_BOOTSTRAP",len(e2),hashlib.sha256(e2).hexdigest(),"byte-identical PASS",flush=True)
        native={k:t/("native_"+k) for k in paths}
        def binaries(data):
            old=build(paths["registers"],data,native["registers"])
            new=build(s3,data,native["reciprocal"])
            assert run(paths["reciprocal"],data)==run(s2,data)==run(cseed,data)==(0,new)
            return old,new
        divisors=[0,1,2,3,5,7,9,15,17,31,33,63,65,127,129,255,257,1009,
                  (1<<16)-1,(1<<16)+1,(1<<30)-1,(1<<30)+1,(1<<31)-1,1<<31,
                  (1<<31)+1,1<<32,1<<63,MAX]
        divisors += [rng.randrange(3,1<<31) for _ in range(90)]
        cases=0
        for q in divisors:
            data=framed([],[],[(11,0),(1,q),(24,0),(9,0),(1,0),(10,0)])
            old,new=binaries(data)
            admitted=2<q<1<<31 and q&(q-1)!=0
            if admitted:
                assert len(new)==len(old)+8
                magic=(1<<64)//q
                assert b"\x49\xbb"+struct.pack("<Q",magic)+b"\x49\xf7\xe3" in new
                assert b"\x48\x0f\x43\xc8" in new
            else:assert old==new
            vals=[0,1,MAX,1<<63,(1<<63)-1]
            if q:
                vals.extend([q-1,q,min(MAX,q+1),MAX-MAX%q])
                k=MAX//q
                vals.extend([max(0,k*q-1),min(MAX,k*q+1)])
            vals.extend(rng.getrandbits(64) for _ in range(32))
            for x in vals:
                if admitted:
                    # Independent proof witness for the emitted multiply-high.
                    approx=(x*((1<<64)//q))>>64
                    rem=x-approx*q
                    assert 0<=rem<2*q and rem-(q if rem>=q else 0)==x%q
                want=(0,pack(x%q)) if q else (75,b"")
                for p in native.values():assert run(p,pack(x))==want,(x,q,p)
                cases+=1
        print("RECIPROCAL_BOUNDARY",len(divisors),"divisors",cases,"paired cases PASS",flush=True)
        good=[
            ("write64 7\nwrite64 input64%0\nexit 0\n",[MAX],(75,pack(7))),
            ("write64 input64%input64\nexit 0\n",[MAX,1009],(0,pack(MAX%1009))),
            ("fn f(a)\nreturn a%1009\nend\nwrite64 input64+f(input64)%17\nexit 0\n",
             [7,MAX],(0,pack(7+(MAX%1009)%17))),
            ("let x=input64\nwhile x<10\nset x=(x+1)%1009\nend\nwrite64 x\nexit 0\n",[0],(0,pack(10))),
        ]
        for _ in range(35):
            q=rng.randrange(3,1<<31);c=rng.getrandbits(64);x=rng.getrandbits(64);n=rng.randrange(200)
            good.append((program(c,q),[x,n],expected(x,n,c,q)))
        for src,values,want in good:
            binaries(ir(src))
            for p in native.values():assert run(p,pack(*values))==want
        malformed=[
            framed([],[],[(1,0),(24,0),(10,0)]),
            framed([],[],[(1,0),(1,3),(24,1),(10,0)]),
            framed([],[],[(16,2),(1,1),(1,3),(24,0),(10,0)]),
            framed([],[],[(1,1),(1,3),(24,0),(16,1),(1,0),(10,0)]),
        ]
        for raw in malformed:
            for p in [paths["registers"],paths["reciprocal"],s2,s3,cseed]:
                assert run(p,raw)==(65,b"")
        print("RECIPROCAL_HOLDOUT",len(good),"programs",len(malformed),"malformed rejects PASS",flush=True)
        for q in (3,1009,2147483647):
            x=0xfedcba9876543210;c=0x123456789abcdef;n=100000
            old,new=binaries(ir(program(c,q)));want=expected(x,n,c,q)
            samples={k:[] for k in native}
            for _ in range(31):
                order=list(native);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns()
                    result=run(native[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                    assert result==want;samples[k].append(elapsed)
            print("RECIPROCAL_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"divisor":q,"iterations":n,
                "bytes":{"registers":len(old),"reciprocal":len(new)},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_DIVISION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

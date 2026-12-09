"""Native strength reduction: exact unsigned wrapping, self-rebuild and timing."""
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
from test_bootstrap_combined import hybrid,hybrid_oracle

ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1226)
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
        for name in ("immediate","strength"):
            src=ROOT/("emit_bootstrap_"+name+".stc");out=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,out],check=True,timeout=65)
            emit[name]=out
        src=ROOT/"emit_bootstrap_strength.stc";cseed=t/"cseed"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3"
        a=build(emit["strength"],own,s2);b=build(s2,own,s3)
        assert a==b and run(cseed,own)==(0,a)
        print("STRENGTH_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in emit}
        def binaries(data):
            old=build(emit["immediate"],data,paths["immediate"])
            new=build(s3,data,paths["strength"])
            for e in (emit["strength"],cseed,s2):assert run(e,data)==(0,new)
            assert len(new)<=len(old)
            return old,new
        def check(data,values,want):
            a,b=binaries(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return a,b
        constants=sorted(set(range(129))|{(1<<64)-i for i in range(1,130)}|
                         {1<<i for i in range(64)}|
                         {(1<<31)-1,1<<31,(1<<31)+1,(1<<32)-1,1<<32,MAX}|
                         {rng.getrandbits(64) for _ in range(70)})
        cases=0
        for q in constants:
            raw=framed([],[],[(11,0),(1,q),(4,0),(9,0),(1,0),(10,0)])
            a,b=binaries(raw)
            power=q>0 and q&(q-1)==0
            small=q<128 or q>=((1<<64)-128)
            short=q<1<<31 or q>=(1<<64)-(1<<31)
            if power or small:
                assert len(a)-len(b)==(8 if short else 24),(q,len(a),len(b))
                encoding=(bytes([0x48,0xc1,0x24,0x24,q.bit_length()-1]) if power else
                          bytes([0x58,0x48,0x6b,0xc0,q&255,0x50]))
                assert encoding in b,(q,encoding)
            else:assert a==b
            for x in (0,1,MAX,1<<63,(1<<63)-1,rng.getrandbits(64),rng.getrandbits(64)):
                want=(0,pack((x*q)&MAX))
                for p in paths.values():assert run(p,pack(x))==want,(q,x,p)
                cases+=1
        print("STRENGTH_BOUNDARY",len(constants),"constants",cases,"paired native cases PASS",flush=True)
        good=[
            ("write64 input64*0\nexit 0\n",[MAX],(0,pack(0))),
            ("write64 7\nwrite64 input64*0\nexit 0\n",[],(74,pack(7))),
            ("write64 7\nwrite64 (input64%0)*0\nexit 0\n",[1],(75,pack(7))),
            ("write64 input64*input64\nexit 0\n",[MAX,MAX],(0,pack(1))),
            ("write64 8*input64\nexit 0\n",[MAX],(0,pack(MAX-7))),
            ("fn f(a)\nreturn a*18446744073709551615\nend\nwrite64 f(input64)*9223372036854775808\nexit 0\n",[3],(0,pack(1<<63))),
            ("let x=1\nwhile x<256\nset x=x*2\nend\nwrite64 x\nexit 0\n",[],(0,pack(256))),
            ("array a[4]\nset a[1]=7\nwrite64 a[4]*0\nexit 0\n",[],(76,b"")),
        ]
        for _ in range(55):
            q=rng.choice(constants);z=rng.choice(constants);x=rng.getrandbits(64)
            src=f"let x=input64\nwrite64 (x*{q}+17)*{z}\nexit 0\n"
            good.append((src,[x],(0,pack(((x*q+17)*z)&MAX))))
        for src,values,want in good:check(ir(src),values,want)
        bad=[
            framed([],[],[(1,1),(4,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(4,1),(10,0)]),
            framed([],[],[(16,2),(1,1),(1,2),(4,0),(10,0)]),
            framed([],[],[(1,1),(1,2),(4,0),(16,1),(1,0),(10,0)]),
            framed([],[(0,[(1,1),(1,2),(4,1),(18,0)])],[(1,0),(10,0)]),
        ]
        for raw in bad:
            for e in [*emit.values(),s2,s3,cseed]:assert run(e,raw)==(65,b"")
        print("STRENGTH_HOLDOUT",len(good),"programs",len(bad),"malformed rejects PASS",flush=True)
        c=0x123456789abcdef;x=0xfedcba9876543210;n=100000
        suites=[("mixed",program(c,1009),expected(x,n,c,1009)),
                ("nested_calls",call_source(c),call_oracle(x,n,c)),
                ("hybrid",hybrid(c,1009),hybrid_oracle(x,n,c,1009))]
        for q in (3,8,MAX):
            loop=f"let x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x=x*{q}+17\nset i=i+1\nend\nwrite64 x\nexit 0\n"
            y=x
            for _ in range(n):y=(y*q+17)&MAX
            suites.append(("multiply_"+str(q),loop,(0,pack(y))))
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        for label,src,want in suites:
            a,b=binaries(ir(src));samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns()
                    result=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                    assert result==want;samples[k].append(elapsed)
            print("STRENGTH_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"cpu":cpu,"os":platform.platform(),
                "workload":label,"iterations":n,"bytes":{"immediate":len(a),"strength":len(b)},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_EXPRESSION_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

"""Main-only update policy: functions must retain the reference encodings."""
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
from test_bootstrap_callee_registers import source as call_source,oracle as call_oracle
from test_bootstrap_combined import hybrid,hybrid_oracle

ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1225)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(src):
            raw=src if isinstance(src,bytes) else src.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0,(st,raw[:100])
            st,code=run(parse,tokens);assert st==0,(st,raw[:100])
            return code
        def build(emitter,data,out):
            st,elf=run(emitter,data);assert st==0 and elf[:4]==b"\x7fELF",(emitter,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        emit={}
        for name in ("immediate","main_update"):
            src=ROOT/("emit_bootstrap_"+name+".stc");out=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,out],check=True,timeout=65)
            emit[name]=out
        src=ROOT/"emit_bootstrap_main_update.stc";cseed=t/"cseed"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3"
        a=build(emit["main_update"],own,s2);b=build(s2,own,s3)
        assert a==b and run(cseed,own)==(0,a)
        print("MAIN_UPDATE_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in emit}
        def binaries(data):
            old=build(emit["immediate"],data,paths["immediate"])
            new=build(s3,data,paths["main_update"])
            for e in (emit["main_update"],cseed,s2):assert run(e,data)==(0,new)
            assert len(new)<=len(old)
            return old,new
        def check(data,values,want):
            old,new=binaries(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return old,new
        vals=[0,1,127,128,(1<<31)-1,1<<31,(1<<32)-1,1<<32,
              (1<<64)-(1<<31)-1,(1<<64)-(1<<31),MAX-1,MAX]
        vals += [rng.getrandbits(31) for _ in range(16)]
        cases=0
        for op,ext in ((2,0),(3,5),(5,6)):
            for q in vals:
                for slot in (0,15,16,62):
                    # Force the target to be the hot main register or a private
                    # function frame slot; arguments are not counted as locals.
                    for function in (False,True):
                        decl=[]
                        for i in range(slot+1):
                            decl.extend([(6,0) if function and i==slot else (11,0) if i==slot else (1,0),
                                         (7,i+int(function))])
                        v=slot+int(function)
                        ops=decl+[(6,v),(1,q),(op,0),(8,v),(6,v)]
                        if function:
                            data=framed([],[(1,ops+[(18,0)])],[(11,0),(17,0),(9,0),(1,0),(10,0)])
                        else:
                            data=framed([],[],ops+[(9,0),(1,0),(10,0)])
                        old,new=binaries(data)
                        admitted=q<1<<31 or q>=(1<<64)-(1<<31)
                        if admitted and not function:
                            assert len(old)-len(new)==(16 if slot<16 else 8),(slot,q,function,len(old),len(new))
                            imm=struct.pack("<I",q&0xffffffff)
                            if function and slot<16:
                                assert bytes([0x48,0x81,0x45+8*ext,(-8*(slot+1))&255])+imm in new
                            elif function:
                                assert bytes([0x48,0x81,0x85+8*ext])+struct.pack("<i",-8*(slot+1))+imm in new
                            else:
                                assert bytes([0x49,0x81,0xc5+8*ext])+imm in new
                        else:assert old==new
                        for x in (0,MAX,rng.getrandbits(64)):
                            want=(0,pack({2:x+q,3:x-q,5:x^q}[op]&MAX))
                            for p in paths.values():assert run(p,pack(x))==want,(p,q,slot,function)
                            cases+=1
        print("MAIN_UPDATE_BOUNDARY",cases,"paired native cases PASS",flush=True)
        # Source paths exercise loop entry at the removed LOAD, independent
        # target slots, immutable parameters, short input and error ordering.
        good=[
            ("let x=input64\nwhile x<9\nset x=x+1\nend\nwrite64 x\nexit 0\n",[0],(0,pack(9))),
            ("let x=input64\nlet y=0\nset y=x+1\nwrite64 x\nwrite64 y\nexit 0\n",[MAX],(0,pack(MAX,0))),
            ("let x=input64\nset x=7+x\nwrite64 x\nexit 0\n",[9],(0,pack(16))),
            ("let x=input64\nset x=x+input64\nwrite64 x\nexit 0\n",[9],(74,b"")),
            ("let x=input64\nset x=x%0+1\nwrite64 x\nexit 0\n",[9],(75,b"")),
            ("fn f(a)\nlet x=a\nwhile x<10\nset x=x+1\nif x==4\ncontinue\nend\nif x==8\nbreak\nend\nend\nreturn x\nend\nwrite64 f(0)\nexit 0\n",[],(0,pack(8))),
        ]
        for _ in range(36):
            c=rng.getrandbits(64);m=rng.choice([3,64,1009,MAX]);x=rng.getrandbits(64);n=rng.randrange(100)
            good.append((hybrid(c,m),[x,n],hybrid_oracle(x,n,c,m)))
        for src,values,want in good:check(ir(src),values,want)
        bad=[
            framed([],[],[(1,1),(7,0),(6,0),(1,1),(2,0),(8,0),(16,3),(1,0),(10,0)]),
            framed([],[],[(1,1),(7,0),(6,0),(1,1),(2,0),(8,0),(16,4),(1,0),(10,0)]),
            framed([],[],[(1,1),(7,0),(6,0),(1,1),(2,0),(8,0),(16,5),(1,0),(10,0)]),
            framed([],[(1,[(6,0),(1,1),(2,0),(8,0),(1,0),(18,0)])],[(1,0),(10,0)]),
            framed([],[],[(1,1),(7,0),(6,0),(1,1),(2,1),(8,0),(1,0),(10,0)]),
            framed([],[],[(1,1),(7,0),(6,0),(1,1),(2,0),(8,1),(1,0),(10,0)]),
        ]
        for raw in bad:
            for e in [*emit.values(),s2,s3,cseed]:assert run(e,raw)==(65,b"")
        print("MAIN_UPDATE_HOLDOUT",len(good),"programs",len(bad),"malformed rejects PASS",flush=True)
        c=0x123456789abcdef;x=0xfedcba9876543210;n=100000
        loop="let x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x=x+17\nset x=x^255\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        y=x
        for _ in range(n):y=((y+17)&MAX)^255
        suites=[("updates",loop,(0,pack(y))),("mixed",program(c,1009),expected(x,n,c,1009)),
                ("nested_calls",call_source(c),call_oracle(x,n,c)),
                ("hybrid",hybrid(c,1009),hybrid_oracle(x,n,c,1009))]
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        for label,src,want in suites:
            old,new=binaries(ir(src));samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns()
                    result=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                    assert result==want;samples[k].append(elapsed)
            print("MAIN_UPDATE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"cpu":cpu,"workload":label,"iterations":n,
                "bytes":{"immediate":len(old),"main_update":len(new)},"runtime":{k:stats(v) for k,v in samples.items()},
                "frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_CFG_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

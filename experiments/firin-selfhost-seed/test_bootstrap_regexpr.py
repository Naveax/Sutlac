"""Stack-free binary assignment: independent native wrapping oracle."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
OPS={2:lambda a,b:(a+b)&MAX,3:lambda a,b:(a-b)&MAX,4:lambda a,b:(a*b)&MAX,5:lambda a,b:a^b}
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1251)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        engines={}
        for name in ("emit_bootstrap_gfni","emit_bootstrap_regexpr","parse_bootstrap_gfni"):
            p=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),p],check=True,timeout=65)
            engines[name]=p
        old,new,gparser=engines.values()
        seed=t/"seed";src=ROOT/"emit_bootstrap_regexpr.stc"
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(raw,parser=parse):
            if isinstance(raw,str):raw=raw.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,d=run(parser,tok);assert st==0,(st,raw[:120]);return d
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3";a=elf(new,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(seed,own)
        print("REGEXPR_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        base=t/"base";fast=t/"fast"
        def build(d):
            a,b=elf(old,d),elf(s3,d)
            for e in (new,seed,s2):assert elf(e,d)==b
            assert len(b)<=len(a)
            put(base,a);put(fast,b);return a,b
        cases=0
        vals=[0,1,MAX,1<<63,(1<<63)-1,0x5555555555555555,0xaaaaaaaaaaaaaaaa]
        # All alias combinations: assignment target can equal either or both sources.
        for op,calc in OPS.items():
            for lhs in range(4):
                for rhs in range(4):
                    for dst in range(4):
                        pre=[v for i in range(4) for v in ((11,0),(7,i))]
                        body=pre+[(6,lhs),(6,rhs),(op,0),(8,dst)]+[v for i in range(4) for v in ((6,i),(9,0))]+[(1,0),(10,0)]
                        a,b=build(framed([],[],body));assert len(a)-len(b)==8
                        for x in vals:
                            v=[x]+[rng.getrandbits(64) for _ in range(3)]
                            expected=v[:];expected[dst]=calc(v[lhs],v[rhs])
                            want=0,pack(*expected)
                            assert run(base,pack(*v))==run(fast,pack(*v))==want
                            cases+=1
        print("REGEXPR_BOUNDARY",cases,"paired cases PASS",flush=True)
        # Function parameter stack homes (positive displacement), mutable
        # local homes (negative displacement), caller main register homes.
        for op,calc in OPS.items():
            funcs=[(2,[(6,0),(7,2),(6,2),(6,1),(op,0),(8,2),(6,2),(18,0)])]
            body=[(11,0),(7,0),(11,0),(7,1),(6,0),(6,1),(17,0),(9,0),(6,0),(9,0),(6,1),(9,0),(1,0),(10,0)]
            a,b=build(framed([],funcs,body));assert len(a)-len(b)==8
            # Exact 24-byte block: mov rax,[rbp-8], ALU rax,[rbp+16],
            # mov [rbp-8],rax. No expression push/pop.
            alu={2:b"\x48\x03\x85",3:b"\x48\x2b\x85",4:b"\x48\x0f\xaf\x85",5:b"\x48\x33\x85"}[op]
            first=b"\x48\x8b\x85"+struct.pack("<i",-8)+b"\x90"
            middle=alu+struct.pack("<i",16)+ (b"\x90" if op!=4 else b"")
            last=b"\x48\x89\x85"+struct.pack("<i",-8)+b"\x90"
            assert first+middle+last in b
            for x in vals:
                for y in vals:
                    want=0,pack(calc(x,y),x,y)
                    assert run(base,pack(x,y))==run(fast,pack(x,y))==want
        good=[
            ("let a=input64\nlet b=input64\nlet c=0\nif a<b\nset c=a-b\nelse\nset c=b-a\nend\nwrite64 c\nexit 0\n",[1,7],(0,pack(MAX-5))),
            ("let a=input64\nlet b=input64\nlet c=0\nif a<b\nset c=a-b\nelse\nset c=b-a\nend\nwrite64 c\nexit 0\n",[7,1],(0,pack(MAX-5))),
            ("array a[4]\nlet x=input64\nlet y=input64\nset x=x*y\nset a[3]=x\nwrite64 a[3]\nexit 0\n",[MAX,3],(0,pack(MAX-2))),
            ("let a=input64\nlet b=input64\nset a=a+b\nwrite64 a\nexit 0\n",[7],(74,b"")),
            ("let a=input64\nlet b=input64\nset a=a+b\nwrite64 a\nwrite64 1%0\nexit 0\n",[7,9],(75,pack(16))),
        ]
        for src,v,w in good:
            build(ir(src))
            assert run(base,pack(*v))==run(fast,pack(*v))==w
        # Mixed ISA feature cache and live array base must not be clobbered.
        identity=0x0102040810204080
        src=f"array a[1]\nlet x=input64\nlet y=input64\nset x=x+y\nset a[0]=x\nwrite64 gfni8(a[0],{identity})\nwrite64 clmullo(x,y)\nexit 0\n"
        build(ir(src,gparser))
        from test_bootstrap_clmul import product
        for x in vals:
            for y in vals:
                q=(x+y)&MAX;want=0,pack(q,product(q,y)[0])
                assert run(base,pack(x,y))==run(fast,pack(x,y))==want
        for _ in range(100):
            vs=[rng.getrandbits(64) for _ in range(12)]
            state=vs[:];lines=[f"let v{j}=input64" for j in range(12)]
            for _ in range(40):
                a,b,c=[rng.randrange(12) for _ in range(3)]
                op=rng.choice(tuple(OPS));lines.append(f"set v{c}=v{a}{'+-*^'[op-2]}v{b}")
                state[c]=OPS[op](state[a],state[b])
            lines.extend(f"write64 v{j}" for j in range(12));lines.append("exit 0")
            a,b=build(ir("\n".join(lines)+"\n"));assert len(a)-len(b)==40*8
            assert run(base,pack(*vs))==run(fast,pack(*vs))==(0,pack(*state))
        for src in ("exit 0\n","write64 input64*3+17\nexit 0\n","let x=input64\nset x=x+17\nwrite64 x\nexit 0\n"):
            d=ir(src);a,b=build(d);assert a==b
        bad=[framed([],[],[(1,1),(7,0),(6,0),(6,0),(2,0),(8,1),(1,0),(10,0)]),
             framed([],[],[(1,1),(7,0),(16,4),(6,0),(6,0),(2,0),(8,0),(1,0),(10,0)])]
        for d in bad:
            for e in (old,new,seed,s2,s3):assert run(e,d)==(65,b"")
        print("REGEXPR_HOLDOUT",196,"function cases",len(good)+100+49,"program cases",len(bad),"rejects PASS",flush=True)
        for op,calc in OPS.items():
            src=f"let x=input64\nlet y=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x=x{'+-*^'[op-2]}y\nset i=i+1\nend\nwrite64 x\nexit 0\n"
            a,b=build(ir(src));n=100000;x=MAX;y=17;z=x
            for _ in range(n):z=calc(z,y)
            payload=pack(x,y,n);want=0,pack(z);paths={"base":base,"regexpr":fast};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("REGEXPR_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "op":op,"iterations":n,"bytes":{"base":len(a),"regexpr":len(b)},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_REGISTER_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

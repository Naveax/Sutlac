"""Left-fold register chain: independent native oracle and exact fallback."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_clmul import product
ROOT=pathlib.Path(__file__).parent
OPS={2:lambda a,b:(a+b)&MAX,3:lambda a,b:(a-b)&MAX,4:lambda a,b:(a*b)&MAX,5:lambda a,b:a^b}
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1252)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        engines=[]
        for name in ("emit_bootstrap_regexpr","emit_bootstrap_regchain","parse_bootstrap_gfni"):
            p=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),p],check=True,timeout=65)
            engines.append(p)
        old,new,gparser=engines
        src=ROOT/"emit_bootstrap_regchain.stc";seed=t/"seed"
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(raw,parser=parse):
            if isinstance(raw,str):raw=raw.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,d=run(parser,tok);assert st==0,(st,raw[:120]);return d
        def elf(e,d):
            st,b=run(e,d);assert st==0 and b[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3"
        a=elf(new,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(seed,own)
        print("REGCHAIN_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        base=t/"base";fast=t/"fast"
        def build(d):
            a,b=elf(old,d),elf(s3,d)
            for e in (new,seed,s2):assert elf(e,d)==b
            assert len(b)<=len(a)
            put(base,a);put(fast,b);return a,b
        vals=[0,1,MAX,1<<63,(1<<63)-1,0x5555555555555555,0xaaaaaaaaaaaaaaaa]
        cases=0
        for op in OPS:
            for op2 in OPS:
                for lhs in range(4):
                    for rhs in range(4):
                        for dst in range(4):
                            pre=[v for i in range(4) for v in ((11,0),(7,i))]
                            body=pre+[(6,lhs),(6,rhs),(op,0),(6,dst),(op2,0),(8,dst)]
                            body += [v for i in range(4) for v in ((6,i),(9,0))]+[(1,0),(10,0)]
                            a,b=build(framed([],[],body));assert len(a)-len(b)==16
                            for x in vals:
                                v=[x]+[rng.getrandbits(64) for _ in range(3)];want=v[:]
                                want[dst]=OPS[op2](OPS[op](v[lhs],v[rhs]),v[dst])
                                assert run(base,pack(*v))==run(fast,pack(*v))==(0,pack(*want))
                                cases+=1
        print("REGCHAIN_ALIAS",cases,"PASS",flush=True)
        # Function parameters are positive RBP offsets; locals negative.
        # No scratch register other than RAX, no expression stack.
        funcs=[(2,[(6,0),(7,2),(6,2),(6,1),(3,0),(6,0),(4,0),(8,2),(6,2),(18,0)])]
        body=[(11,0),(7,0),(11,0),(7,1),(6,0),(6,1),(17,0),(9,0),(6,0),(9,0),(6,1),(9,0),(1,0),(10,0)]
        a,b=build(framed([],funcs,body));assert len(a)-len(b)==16
        block=(b"\x48\x8b\x85"+struct.pack("<i",-8)+b"\x90"
               +b"\x48\x2b\x85"+struct.pack("<i",16)+b"\x90"
               +b"\x48\x0f\xaf\x85"+struct.pack("<i",24)
               +b"\x48\x89\x85"+struct.pack("<i",-8)+b"\x90")
        assert block in b
        for x in vals:
            for y in vals:
                assert run(base,pack(x,y))==run(fast,pack(x,y))==(0,pack(((x-y)*x)&MAX,x,y))
        for _ in range(128):
            n=rng.randrange(2,65);v=[rng.getrandbits(64) for _ in range(12)];dst=rng.randrange(12)
            body=[p for i in range(12) for p in ((11,0),(7,i))]
            lhs=rng.randrange(12);body.append((6,lhs));acc=v[lhs]
            for _ in range(n):
                op=rng.choice(tuple(OPS));rhs=rng.randrange(12)
                body.extend(((6,rhs),(op,0)));acc=OPS[op](acc,v[rhs])
            body.append((8,dst));body.extend(p for i in range(12) for p in ((6,i),(9,0)));body.extend(((1,0),(10,0)))
            a,b=build(framed([],[],body));assert len(a)-len(b)==8*n
            expected=v[:];expected[dst]=acc
            assert run(base,pack(*v))==run(fast,pack(*v))==(0,pack(*expected))
        # Legacy exact fallback: right-associated, immediate, call and single binary.
        for source in ("exit 0\n","let a=input64\nlet b=input64\nset a=a+b\nwrite64 a\nexit 0\n",
                       "let a=input64\nlet b=input64\nlet c=input64\nset a=a+(b*c)\nwrite64 a\nexit 0\n",
                       "let a=input64\nlet b=input64\nset a=a+b+7\nwrite64 a\nexit 0\n"):
            a,b=build(ir(source));assert a==b
        # Mixed cache/array feature path, and conditional backedge relocation.
        source="array a[1]\nlet x=input64\nlet y=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x=(x+y)^y\nset i=i+1\nend\nset a[0]=x\nwrite64 gfni8(a[0],72624976668147840)\nwrite64 clmullo(x,y)\nexit 0\n"
        a,b=build(ir(source,gparser));assert len(a)-len(b)==16
        for x in vals:
            for y in vals:
                for n in (0,1,17):
                    z=x
                    for _ in range(n):z=((z+y)&MAX)^y
                    assert run(base,pack(x,y,n))==run(fast,pack(x,y,n))==(0,pack(z,product(z,y)[0]))
        assert run(base,pack(1,2))==run(fast,pack(1,2))==(74,b"")
        # Illegal branch into expression, invalid store and wrong-depth arithmetic.
        bad=[[(1,1),(7,0),(16,4),(6,0),(6,0),(2,0),(6,0),(3,0),(8,0),(1,0),(10,0)],
             [(1,1),(7,0),(6,0),(6,0),(2,0),(6,0),(3,0),(8,1),(1,0),(10,0)],
             [(1,1),(7,0),(6,0),(2,0),(8,0),(1,0),(10,0)]]
        for body in bad:
            for e in (old,new,seed,s2,s3):assert run(e,framed([],[],body))==(65,b"")
        print("REGCHAIN_HOLDOUT",49,"function",128,"random chains",147,"mixed ISA/loop",4,"fallback",3,"rejects PASS",flush=True)
        for width in (2,4,8,16):
            src="let x=input64\nlet y=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x="+"x"+"+y"*width+"\nset i=i+1\nend\nwrite64 x\nexit 0\n"
            a,b=build(ir(src));assert len(a)-len(b)==width*8
            n=100000;x=MAX;y=17;payload=pack(x,y,n);want=0,pack((x+n*width*y)&MAX)
            paths={"regexpr":base,"regchain":fast};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);samples[k].append(time.perf_counter_ns()-start)
                    assert actual==want
            print("REGCHAIN_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),"cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),"width":width,"iterations":n,"bytes":{"regexpr":len(a),"regchain":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_REGISTER_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

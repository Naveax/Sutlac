"""Right-fold local-load chains, wrapping oracle and exact fallbacks."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_clmul import product
ROOT=pathlib.Path(__file__).parent
OPS={2:lambda a,b:(a+b)&MAX,3:lambda a,b:(a-b)&MAX,4:lambda a,b:(a*b)&MAX,5:lambda a,b:a^b}
COMM=(2,4,5)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1253)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        engines=[]
        for name in ("emit_bootstrap_regchain","emit_bootstrap_regfold","parse_bootstrap_gfni"):
            p=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),p],check=True,timeout=65)
            engines.append(p)
        old,new,gparser=engines
        src=ROOT/"emit_bootstrap_regfold.stc";seed=t/"seed"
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
        print("REGFOLD_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        base=t/"base";fast=t/"fast"
        def build(d):
            a,b=elf(old,d),elf(s3,d)
            for e in (new,seed,s2):assert elf(e,d)==b
            assert len(b)<=len(a)
            put(base,a);put(fast,b);return a,b
        vals=[0,1,MAX,1<<63,(1<<63)-1,0x5555555555555555,0xaaaaaaaaaaaaaaaa]
        def body(ids,ops,dst,locals_count):
            pre=[v for i in range(locals_count) for v in ((11,0),(7,i))]
            return pre+[(6,i) for i in ids]+[(op,0) for op in ops]+[(8,dst)]+[v for i in range(locals_count) for v in ((6,i),(9,0))]+[(1,0),(10,0)]
        def oracle(ids,ops,v):
            acc=v[ids[-1]]
            for j,op in enumerate(ops):
                acc=OPS[op](v[ids[-2-j]],acc)
            return acc
        cases=0
        for inner in OPS:
            for outer in COMM:
                for lhs in range(3):
                    for mid in range(3):
                        for rhs in range(3):
                            for dst in range(3):
                                ids=[lhs,mid,rhs];ops=[inner,outer]
                                a,b=build(framed([],[],body(ids,ops,dst,3)));assert len(a)-len(b)==16
                                for x in vals:
                                    v=[x]+[rng.getrandbits(64) for _ in range(2)];want=v[:]
                                    want[dst]=oracle(ids,ops,v)
                                    assert run(base,pack(*v))==run(fast,pack(*v))==(0,pack(*want))
                                    cases+=1
        print("REGFOLD_ALIAS",cases,"PASS",flush=True)
        funcs=[(2,[(6,0),(7,2),(6,0),(6,2),(6,1),(3,0),(4,0),(8,2),(6,2),(18,0)])]
        mainbody=[(11,0),(7,0),(11,0),(7,1),(6,0),(6,1),(17,0),(9,0),(6,0),(9,0),(6,1),(9,0),(1,0),(10,0)]
        a,b=build(framed([],funcs,mainbody));assert len(a)-len(b)==16
        block=(b"\x48\x8b\x85"+struct.pack("<i",-8)+b"\x90"
               +b"\x48\x2b\x85"+struct.pack("<i",16)+b"\x90"
               +b"\x48\x0f\xaf\x85"+struct.pack("<i",24)
               +b"\x48\x89\x85"+struct.pack("<i",-8)+b"\x90")
        assert block in b
        for x in vals:
            for y in vals:
                assert run(base,pack(x,y))==run(fast,pack(x,y))==(0,pack((x*(x-y))&MAX,x,y))
        for n in [2,3,4,8,16,32,63]+[rng.randrange(2,64) for _ in range(121)]:
            v=[rng.getrandbits(64) for _ in range(12)];dst=rng.randrange(12)
            ids=[rng.randrange(12) for _ in range(n+1)];ops=[rng.choice(tuple(OPS))]+[rng.choice(COMM) for _ in range(n-1)]
            a,b=build(framed([],[],body(ids,ops,dst,12)));assert len(a)-len(b)==8*n
            want=v[:];want[dst]=oracle(ids,ops,v)
            assert run(base,pack(*v))==run(fast,pack(*v))==(0,pack(*want))
        # No changes for noncommutative outer or middle subtraction, side effects, left fold.
        fallback=[
          "exit 0\n",
          "let a=input64\nlet b=input64\nset a=a+b\nwrite64 a\nexit 0\n",
          "let a=input64\nlet b=input64\nlet c=input64\nset a=(a+b)*c\nwrite64 a\nexit 0\n",
          "let a=input64\nlet b=input64\nlet c=input64\nset a=a-(b+c)\nwrite64 a\nexit 0\n",
          "let a=input64\nlet b=input64\nlet c=input64\nset a=a+(b-(c+a))\nwrite64 a\nexit 0\n",
          "let a=input64\nlet b=input64\nset a=a+(input64*b)\nwrite64 a\nexit 0\n",
          "let a=input64\nlet b=input64\nset a=a+(b%0)\nwrite64 a\nexit 0\n",
          "array a[1]\nlet x=input64\nlet y=input64\nset x=x+(y*a[0])\nwrite64 x\nexit 0\n",
          "let a=input64\nlet b=input64\nset a=a+(b*7)\nwrite64 a\nexit 0\n",
          "let a=input64\nlet b=input64\nlet c=input64\nset a=(a+b)*(b+c)\nwrite64 a\nexit 0\n"]
        for source in fallback:
            a,b=build(ir(source));assert a==b
        source="array a[1]\nlet x=input64\nlet y=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x=x^(y-x)\nset i=i+1\nend\nset a[0]=x\nwrite64 gfni8(a[0],72624976668147840)\nwrite64 clmullo(x,y)\nexit 0\n"
        a,b=build(ir(source,gparser));assert len(a)-len(b)==16
        for x in vals:
            for y in vals:
                for n in (0,1,17):
                    z=x
                    for _ in range(n):z=z^((y-z)&MAX)
                    assert run(base,pack(x,y,n))==run(fast,pack(x,y,n))==(0,pack(z,product(z,y)[0]))
        assert run(base,pack(1,2))==run(fast,pack(1,2))==(74,b"")
        bad=[[(1,1),(7,0),(16,4),(6,0),(6,0),(6,0),(2,0),(4,0),(8,0),(1,0),(10,0)],
             [(1,1),(7,0),(6,0),(6,0),(6,0),(2,0),(4,0),(8,1),(1,0),(10,0)],
             [(1,1),(7,0),(6,0),(6,0),(2,0),(4,0),(8,0),(1,0),(10,0)]]
        for d in bad:
            for e in (old,new,seed,s2,s3):assert run(e,framed([],[],d))==(65,b"")
        print("REGFOLD_HOLDOUT",49,"function",128,"random chains",147,"mixed ISA/loop",len(fallback),"fallback",len(bad),"rejects PASS",flush=True)
        for width in (2,4,8,16):
            expr="y"
            for _ in range(width-1):expr="y+("+expr+")"
            expr="x+("+expr+")"
            src="let x=input64\nlet y=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x="+expr+"\nset i=i+1\nend\nwrite64 x\nexit 0\n"
            a,b=build(ir(src));assert len(a)-len(b)==width*8
            n=100000;x=MAX;y=17;payload=pack(x,y,n);want=0,pack((x+n*width*y)&MAX)
            paths={"regchain":base,"regfold":fast};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);samples[k].append(time.perf_counter_ns()-start)
                    assert actual==want
            print("REGFOLD_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),"cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),"width":width,"iterations":n,"bytes":{"regchain":len(a),"regfold":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_REGISTER_ALLOCATOR NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

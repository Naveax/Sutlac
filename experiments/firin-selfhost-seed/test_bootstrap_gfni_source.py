"""GFNI source intrinsics: independent bit-matrix oracle, native bootstrap and legacy grammar."""
import hashlib,pathlib,random,subprocess,sys,tempfile
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_clmul import product
from test_bootstrap_gfni import oracle
ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0x6F4145)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";old=bundle/"parse_bootstrap_module";oldemit=bundle/"emit_bootstrap_module"
        engines={}
        for name in ("parse_bootstrap_clmul","parse_bootstrap_gfni","emit_bootstrap_gfni","rewrite_clmul_pair"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        parent,parser,emit,rw=engines.values()
        seed=t/"seed"
        subprocess.run([cc,ROOT/"parse_bootstrap_gfni.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def tok(raw):
            if isinstance(raw,str):raw=raw.encode()
            st,v=run(lex,pack(len(raw),*raw));assert st==0
            return v
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        own=tok((ROOT/"parse_bootstrap_gfni.stc").read_bytes())
        st,data=run(parser,own);assert st==0 and run(seed,own)==(0,data)==run(old,own)
        st,a=run(oldemit,data);assert st==0
        s2=t/"s2";s3=t/"s3";put(s2,a)
        st,d=run(s2,own);assert st==0 and d==data
        st,b=run(oldemit,d);assert st==0 and b==a;put(s3,b)
        assert run(s3,own)==(0,data)
        print("GFNI_SOURCE_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        def parse(src):
            tokens=tok(src);result=run(parser,tokens)
            for p in (seed,s2,s3):assert run(p,tokens)==result
            return result
        base=t/"base";fast=t/"fast"
        def build(src):
            st,data=parse(src);assert st==0,(src,st)
            st,a=run(emit,data);assert st==0,(src,st)
            st,new=run(rw,data);assert st==0
            st,b=run(emit,new);assert st==0
            put(base,a);put(fast,b)
            return data,new
        for mode,name in enumerate(("gfni8","gfnis8")):
            src=f"write64 {name}(input64,input64)\nexit 0\n"
            data,new=build(src)
            assert data==new==framed([],[],[(11,0),(11,0),(30,mode),(9,0),(1,0),(10,0)])
            assert run(parent,tok(src))==(65,b"")
        identity=0x0102040810204080
        vals=[0,1,2,MAX,identity,0x8040201008040201]+[1<<i for i in range(64)]
        pairs=[(x,m) for x in vals for m in vals]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(3000)]
        src="let x=input64\nlet m=input64\nwrite64 gfni8(x,m)\nwrite64 gfnis8(x,m)\nwrite64 gfni8(clmullo(x,m)^clmulhi(x,m),m)\nexit 0\n"
        data,new=build(src);assert data!=new
        for x,m in pairs:
            lo,hi=product(x,m);v=oracle(x,m)
            want=0,pack(v,v,oracle(lo^hi,m))
            for p in (base,fast):assert run(p,pack(x,m))==want,(x,m)
        for payload in (b"",pack(1),pack(1)+b"\0"):
            for p in (base,fast):assert run(p,payload)==(74,b"")
        print("GFNI_SOURCE_BOUNDARY",len(pairs),"paired cases PASS",flush=True)
        good=[
            (f"fn f(x,m)\nreturn gfni8(x,m)\nend\nwrite64 f(input64,{identity})\nexit 0\n",[MAX],(0,pack(MAX))),
            (f"write64 gfni8(gfnis8(input64,{identity}),{identity})\nexit 0\n",[17],(0,pack(17))),
            (f"array a[4]\nset a[3]=gfni8(input64,{identity})\nwrite64 a[3]\nexit 0\n",[7],(0,pack(7))),
            (f"fn z()\nreturn 7\nend\nwrite64 gfni8(z(),{identity})\nexit 0\n",[],(0,pack(7))),
            (f"if gfni8(7,{identity})==7\nwrite64 1\nelse\nwrite64 0\nend\nexit 0\n",[],(0,pack(1))),
            ("write64 7\nwrite64 gfni8(1%0,input64)\nexit 0\n",[],(75,pack(7))),
            (f"write64 gfni8(shl64(1,63)+3,{identity})\nexit 0\n",[],(0,pack((1<<63)+3))),
        ]
        for src,v,w in good:
            build(src)
            for p in (base,fast):assert run(p,pack(*v))==w,(src,w)
        bad=[]
        for name in ("gfni8","gfnis8"):
            bad.extend([f"write64 {name}{a}\nexit 0\n" for a in ("()","(1)","(1,)","(,1)","(1,2,3)","(1,,2)","(1,2,)","(1,2","")])
            bad.extend([f"let {name}=1\nexit 0\n",f"fn {name}(a)\nreturn a\nend\nexit 0\n",f"fn f({name})\nreturn 1\nend\nexit 0\n",f"array {name}[1]\nexit 0\n"])
        for src in bad:assert parse(src)==(65,b""),src
        legacy=["exit 0\n","write64 input64*3+17\nexit 0\n",
                "fn f(a,b)\nreturn a+b\nend\nwrite64 f(7,9)\nexit 0\n",
                "write64 shr64(shl64(7,2),1)\nexit 0\n",
                "array a[8]\nset a[3]=7\nwrite64 a[3]\nexit 0\n"]
        legacy.extend(f"write64 {name}(input64,input64)\nexit 0\n" for name in ("clmullo","clmulhi","clmulslo","clmulshi"))
        for src in legacy:assert parse(src)==run(parent,tok(src))
        print("GFNI_SOURCE_HOLDOUT",len(good),"programs",len(bad),"rejects",len(legacy),"legacy identities PASS",flush=True)
    print("DEFAULT_DRIVER_GFNI NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

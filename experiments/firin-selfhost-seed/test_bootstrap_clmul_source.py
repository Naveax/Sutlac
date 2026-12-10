"""Opt-in GF2 source intrinsics; parser/bootstrap/IR/native differential."""
import hashlib,pathlib,random,subprocess,sys,tempfile
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_clmul import product
ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xC1A4B43)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";old=bundle/"parse_bootstrap_module";oldemit=bundle/"emit_bootstrap_module"
        engines={}
        for name in ("parse_bootstrap_clmul","emit_bootstrap_clmul_cached","emit_bootstrap_clmul_pair","rewrite_clmul_pair"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        parser,verify,emit,rw=engines.values()
        seed=t/"seed"
        subprocess.run([cc,ROOT/"parse_bootstrap_clmul.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def tokens(raw):
            if isinstance(raw,str):raw=raw.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            return tok
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        own=tokens((ROOT/"parse_bootstrap_clmul.stc").read_bytes())
        st,data=run(parser,own);assert st==0 and run(seed,own)==(0,data)==run(old,own)
        st,a=run(oldemit,data);assert st==0
        s2=t/"s2";s3=t/"s3";put(s2,a)
        assert run(s2,own)==(0,data)
        st,b=run(oldemit,data);assert st==0 and b==a;put(s3,b)
        assert run(s3,own)==(0,data)
        print("CLMUL_SOURCE_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        base=t/"base";fast=t/"fast"
        def parse(src):
            tok=tokens(src);st,data=run(parser,tok)
            for p in (seed,s2,s3):assert run(p,tok)==(st,data)
            return st,data
        def build(src):
            st,data=parse(src);assert st==0,(src,st)
            st,a=run(verify,data);assert st==0
            st,new=run(rw,data);assert st==0
            st,b=run(emit,new);assert st==0
            put(base,a);put(fast,b)
            return data,new
        names=("clmullo","clmulhi","clmulslo","clmulshi")
        for j,name in enumerate(names):
            src=f"write64 {name}(input64,input64)\nexit 0\n"
            data,new=build(src);assert data==new==framed([],[],[(11,0),(11,0),(27+j%2,j//2),(9,0),(1,0),(10,0)])
            assert run(old,tokens(src))==(65,b"")
        vals=[0,1,2,3,MAX,1<<63,0x5555555555555555,0xaaaaaaaaaaaaaaaa]+[1<<i for i in range(64)]
        pairs=[(a,b) for a in vals for b in vals]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(1024)]
        src="let a=input64\nlet b=input64\n"+"".join(f"write64 {n}(a,b)\n" for n in names)+"write64 clmullo(a,b)^clmulhi(a,b)\nwrite64 clmulslo(a,b)-clmulshi(a,b)\nexit 0\n"
        data,new=build(src);assert new!=data
        for a,b in pairs:
            lo,hi=product(a,b);want=0,pack(lo,hi,lo,hi,lo^hi,(lo-hi)&MAX)
            for p in (base,fast):assert run(p,pack(a,b))==want
        for payload in (b"",pack(1),pack(1)+b"\x00"):
            for p in (base,fast):assert run(p,payload)==(74,b"")
        print("CLMUL_SOURCE_BOUNDARY",len(pairs),"paired cases PASS",flush=True)
        good=[
            ("fn f(a,b)\nreturn clmullo(a,b)^clmulhi(a,b)\nend\nwrite64 f(input64,input64)\nexit 0\n",[3,7],(0,pack(9))),
            ("write64 clmullo(clmullo(3,7),5)\nexit 0\n",[],(0,pack(product(product(3,7)[0],5)[0]))),
            ("write64 clmulhi(shl64(1,63),3+1)\nexit 0\n",[],(0,pack(2))),
            ("array a[4]\nset a[3]=clmullo(3,7)\nwrite64 clmulslo(a[3],5)\nexit 0\n",[],(0,pack(product(9,5)[0]))),
            ("fn z()\nreturn 3\nend\nwrite64 clmullo(z(),z())\nexit 0\n",[],(0,pack(5))),
            ("let a=3\nif clmullo(a,7)==9\nwrite64 1\nelse\nwrite64 0\nend\nexit 0\n",[],(0,pack(1))),
            ("write64 7\nwrite64 clmullo(1%0,input64)\nexit 0\n",[],(75,pack(7))),
        ]
        for src,v,w in good:
            build(src)
            for p in (base,fast):assert run(p,pack(*v))==w,(src,w)
        bad=[]
        for name in names:
            bad.extend([f"write64 {name}{args}\nexit 0\n" for args in ("()","(1)","(1,)","(,1)","(1,2,3)","(1,,2)","(1,2,)","(1,2","")])
            bad.extend([f"let {name}=1\nexit 0\n",f"fn {name}(a)\nreturn a\nend\nexit 0\n",f"fn f({name})\nreturn 1\nend\nexit 0\n",f"array {name}[1]\nexit 0\n"])
        for src in bad:assert parse(src)==(65,b""),src
        legacy=("exit 0\n","write64 input64*3+17\nexit 0\n",
                "fn f(a,b)\nreturn a+b\nend\nwrite64 f(7,9)\nexit 0\n",
                "write64 shr64(shl64(7,2),1)\nexit 0\n",
                "array a[8]\nset a[3]=7\nwrite64 a[3]\nexit 0\n")
        for src in legacy:assert parse(src)==run(old,tokens(src))
        print("CLMUL_SOURCE_HOLDOUT",len(good),"programs",len(bad),"rejects",len(legacy),"legacy IR identities PASS",flush=True)
    print("DEFAULT_DRIVER_CLMUL NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

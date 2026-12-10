"""Opt-in four-word stdout record coalescing for private blocking streams.
No arbitrary-program I/O promotion. Exact native output and old emitter differential.
"""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_hash_intern import frame,longname,oracle,bucket
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
BLOCK=bytes.fromhex("585a5941585052514150b801000000bf010000004889e6ba200000000f054883c4204883f820740cbf4a000000b83c0000000f050f1f4000")
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1260)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);old=bundle/"emit_bootstrap_module";new=t/"batch";seed=t/"seed"
        src=ROOT/"emit_bootstrap_batch_write.stc"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,new],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(raw):
            if isinstance(raw,str):raw=raw.encode()
            st,tok=run(bundle/"lexer_bootstrap",pack(len(raw),*raw));assert st==0
            st,d=run(bundle/"parse_bootstrap_module",tok);assert st==0
            return d
        def elf(e,d):
            st,b=run(e,d);assert st==0 and b[:4]==b"\x7fELF"
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):p.write_bytes(b);p.chmod(0o700)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3"
        a=elf(new,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(seed,own)
        print("BATCH_WRITE_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        base=t/"base";fast=t/"fast"
        def build(d,groups=None):
            a,b=elf(old,d),elf(s3,d)
            for e in (new,seed,s2):assert elf(e,d)==b
            if groups is not None:
                assert len(a)-len(b)==136*groups,(len(a),len(b),groups)
                assert b.count(BLOCK)==groups
                if groups==0:assert a==b
            put(base,a);put(fast,b);return a,b
        vals=[0,1,MAX,1<<63,(1<<63)-1,0x5555555555555555,0xaaaaaaaaaaaaaaaa]
        cases=0
        for n in range(1,17):
            source="let x=input64\nlet y=input64\n"+"".join("write64 "+["x","y","x+y","x-y","x*y","x^y","18446744073709551615"][i%7]+"\n" for i in range(n))+"exit 0\n"
            build(ir(source),n//4)
            for x in vals:
                for y in vals:
                    v=[x,y,(x+y)&MAX,(x-y)&MAX,(x*y)&MAX,x^y,MAX]
                    want=0,pack(*(v[i%7] for i in range(n)))
                    assert run(base,pack(x,y))==run(fast,pack(x,y))==want
                    cases+=1
        print("BATCH_WRITE_ORACLE",cases,"PASS",flush=True)
        # Branch into the second/third/fourth record prevents fusion across entry.
        for skip in (1,2,3):
            body=[(1,1),(7,0),(16,3+skip*2)]
            body += [v for i in range(4) for v in ((1,i+1),(9,0))]
            body += [(1,0),(10,0)]
            build(framed([],[],body),0)
            assert run(base,b"")==run(fast,b"")==(0,pack(*range(skip+1,5)))
        # Side effects and possible traps split batches. Already committed output survives.
        fallback=[
            ("write64 1\nwrite64 2\nwrite64 input64\nwrite64 4\nexit 0\n",b"",74,pack(1,2)),
            ("write64 1\nwrite64 2\nwrite64 3%0\nwrite64 4\nexit 0\n",b"",75,pack(1,2)),
            ("array a[1]\nwrite64 1\nwrite64 2\nwrite64 a[1]\nwrite64 4\nexit 0\n",b"",76,pack(1,2)),
            ("fn f(x)\nreturn x+1\nend\nwrite64 1\nwrite64 2\nwrite64 f(3)\nwrite64 5\nexit 0\n",b"",0,pack(1,2,4,5)),
            ("let x=0\nwrite64 1\nwrite64 2\nset x=3\nwrite64 x\nwrite64 4\nexit 0\n",b"",0,pack(1,2,3,4))]
        for raw,payload,status,want in fallback:
            build(ir(raw),0)
            assert run(base,payload)==run(fast,payload)==(status,want)
        source="let x=input64\nlet i=0\nwhile i<x\nwrite64 i\nwrite64 i+1\nwrite64 i+2\nwrite64 i+3\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        build(ir(source),1)
        for n in (0,1,2,17,100):
            want=0,pack(*[v for i in range(n) for v in (i,i+1,i+2,i+3)],n)
            assert run(base,pack(n))==run(fast,pack(n))==want
        for d in ([(1,0),(9,0),(1,0),(9,0),(1,0),(9,0),(9,0),(1,0),(10,0)],
                  [(1,1),(7,0),(16,4),(1,1),(1,2),(2,0),(9,0),(1,0),(10,0)]):
            for e in (old,new,seed,s2,s3):assert run(e,framed([],[],d))==(65,b"")
        print("BATCH_WRITE_GUARDS",3,"branch entries",5,"effect fallbacks",5,"loop",2,"rejects PASS",flush=True)
        d=ir((ROOT/"lexer_bootstrap_adaptive_intern.stc").read_bytes());a,b=build(d,3)
        lexer=t/"lexer";put(lexer,b)
        unique=[longname(i) for i in range(2049)]
        for n in (0,1,8,31,32,33,128,512,1024,2048,2049):
            names=unique[:n];payload=frame(b" ".join(names)+(b" " if names else b""))
            assert run(base,payload)==run(fast,payload)==oracle(names)
        for lane in range(8):
            for x in range(256):
                payload=frame(b" "*lane+bytes([x])+b"\n")
                assert run(base,payload)==run(fast,payload)
        for _ in range(128):
            raw=b" ".join(rng.choices([b"let",b"long_variable",b"123",b"=",b"\n",b"x",b"18446744073709551615",b"^",b"@"],k=rng.randrange(1,100)))
            payload=frame(raw);assert run(base,payload)==run(fast,payload)
        print("BATCH_WRITE_LEXER",2187,"differential cases PASS",flush=True)
        if len(sys.argv)==4:
            # Only normal jobs execute independent rivals, not sanitizer diagnostics.
            subprocess.run([sys.executable,ROOT/"test_intern_rivals.py",bundle,lexer],check=True,timeout=180)
    print("GENERAL_IO_PROMOTION NOT_RUN; FULL_SELF_HOST NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

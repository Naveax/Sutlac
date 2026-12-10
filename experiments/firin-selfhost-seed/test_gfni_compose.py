"""Compose constant byte matrices: independently verify IR and native outputs."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_gfni import oracle
ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0x6F4146)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";engines={}
        for name in ("parse_bootstrap_gfni","emit_bootstrap_gfni","rewrite_gfni_compose"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        parser,emit,rw=engines.values()
        seed=t/"seed"
        subprocess.run([cc,ROOT/"rewrite_gfni_compose.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parser,tok);assert st==0,(st,s[:120]);return data
        def elf(data):
            st,b=run(emit,data);assert st==0 and b[:4]==b"\x7fELF",(st,data[:64]);return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        base=t/"base";fast=t/"fast"
        def build(data):
            a=elf(data)
            st,new=run(rw,data);assert st==0 and run(seed,data)==(0,new)
            b=elf(new)
            assert run(rw,new)==(0,new)
            put(base,a);put(fast,b)
            return new,a,b
        def apply(x,matrices):
            for m in matrices:x=oracle(x,m)
            return x
        # Build a packed matrix independently from transformed basis vectors.
        def combined(matrices):
            cols=[apply(1<<j,matrices)&255 for j in range(8)]
            return sum(((cols[j]>>i)&1)<<(8*(7-i)+j) for i in range(8) for j in range(8))
        ident=0x0102040810204080
        mats=[0,MAX,ident,0x8040201008040201,1,1<<63]
        chains=[[a,b] for a in mats for b in mats]
        chains += [[rng.getrandbits(64) for _ in range(rng.randrange(2,9))] for _ in range(92)]
        cases=0
        for mode,name in enumerate(("gfni8","gfnis8")):
            for chain in chains:
                expr="input64"
                for m in chain:expr=f"{name}({expr},{m})"
                raw=ir(f"write64 {expr}\nexit 0\n");new,a,b=build(raw)
                assert new==framed([],[],[(11,0),(1,combined(chain)),(30,mode),(9,0),(1,0),(10,0)])
                assert len(a)>len(b)
                for x in [0,1,MAX,1<<63,*[rng.getrandbits(64) for _ in range(8)]]:
                    want=0,pack(apply(x,chain))
                    for p in (base,fast):assert run(p,pack(x))==want
                    cases+=1
                for p in (base,fast):assert run(p,b"")== (74,b"")
        print("GFNI_COMPOSE_BOUNDARY",cases,"paired native cases PASS",flush=True)
        changed=[
            (f"fn f(x)\nreturn gfni8(gfni8(x,{ident}),{ident})\nend\nwrite64 f(input64)\nexit 0\n",[7],(0,pack(7))),
            (f"write64 7\nwrite64 gfni8(gfni8(1%0,{ident}),0)\nexit 0\n",[],(75,pack(7))),
            (f"array a[1]\nwrite64 gfni8(gfni8(a[1],0),0)\nexit 0\n",[],(76,b"")),
            (f"let x=input64\nif x<3\nset x=gfni8(gfni8(x,{ident}),0)\nelse\nset x=gfni8(gfni8(x,0),{ident})\nend\nwrite64 x\nexit 0\n",[7],(0,pack(0))),
        ]
        unchanged=[
            (f"write64 gfnis8(gfni8(input64,{ident}),{ident})\nexit 0\n",[7],(0,pack(7))),
            (f"write64 gfni8(gfni8(input64,input64),{ident})\nexit 0\n",[7,ident],(0,pack(7))),
            (f"write64 gfni8(gfni8(input64,{ident}),input64)\nexit 0\n",[7,ident],(0,pack(7))),
            (f"write64 gfni8(input64,{ident})+gfni8(input64,{ident})\nexit 0\n",[7,9],(0,pack(16))),
        ]
        for fixtures,expected in ((changed,True),(unchanged,False)):
            for src,values,want in fixtures:
                raw=ir(src);new,a,b=build(raw);assert (raw!=new)==expected
                for p in (base,fast):assert run(p,pack(*values))==want
        print("GFNI_COMPOSE_HOLDOUT",len(changed),"changed",len(unchanged),"exact fallbacks PASS",flush=True)
        m1=0x8040201008040201;m2=0x0123456789abcdef
        for mode,name in enumerate(("gfni8","gfnis8")):
            src=f"let x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x={name}({name}(x,{m1}),{m2})\nset i=i+1\nend\nwrite64 x\nexit 0\n"
            new,a,b=build(ir(src));n=10000;x=MAX;y=x
            for _ in range(n):y=apply(y,(m1,m2))
            want=0,pack(y);payload=pack(x,n)
            paths={"base":base,"compose":fast};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("GFNI_COMPOSE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"mode":mode,
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "iterations":n,"bytes":{"base":len(a),"compose":len(b)},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MATRIX_RECURRENCE NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

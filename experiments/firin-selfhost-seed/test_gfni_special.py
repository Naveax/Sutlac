"""Exact constant-time special GF2 recurrence: independent column oracle."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_gfni import oracle
from test_gfni_power import power,source,apply_byte
ROOT=pathlib.Path(__file__).parent
IDENT=0x0102040810204080

def matrix(cols):
    return sum(((cols[j]>>i)&1)<<(8*(7-i)+j)
               for i in range(8) for j in range(8))

def classification(m):
    cols=tuple(oracle(1<<j,m)&255 for j in range(8))
    squared=tuple(apply_byte(c,cols) for c in cols)
    if m==IDENT:return 1
    if squared==cols:return 2
    if squared==tuple(1<<j for j in range(8)):return 3
    return 0

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0x6F4149)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";engines={}
        for name in ("parse_bootstrap_gfni","emit_bootstrap_gfni","rewrite_gfni_power_compact","rewrite_gfni_special"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        parser,emit,compact,rw=engines.values();seed=t/"seed"
        subprocess.run([cc,ROOT/"rewrite_gfni_special.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parser,tok);assert st==0,(st,s[:120]);return data
        def elf(data):
            st,b=run(emit,data);assert st==0 and b[:4]==b"\x7fELF",(st,data[:80]);return b
        paths={k:t/k for k in ("base","compact","special")}
        def build(data):
            a=elf(data)
            st,new=run(rw,data);assert st==0 and run(seed,data)==(0,new)
            b=elf(new);assert run(rw,new)==(0,new)
            st,c=run(compact,data);assert st==0
            for k,blob in zip(paths,(a,elf(c),b)):
                p=paths[k];p.write_bytes(blob);p.chmod(0o700)
            return new
        mats={IDENT,0,0x8040201008040201}
        # Block projections [I B;0 0] and involutions [I B;0 I].
        # Include nontrivial singular and invertible matrices.
        for _ in range(32):
            rank=rng.randrange(1,8)
            b=[rng.randrange(1<<rank) for _ in range(8-rank)]
            mats.add(matrix(tuple(1<<j for j in range(rank))+tuple(b)))
            mats.add(matrix(tuple(1<<j for j in range(rank))+
                            tuple(v|(1<<(j+rank)) for j,v in enumerate(b))))
        for i in range(8):
            cols=[1<<j for j in range(8)]
            cols[0],cols[i]=cols[i],cols[0];mats.add(matrix(cols))
        mats=sorted(mats)
        assert {classification(m) for m in mats}=={1,2,3}
        cases=huge=0
        for mode,name in enumerate(("gfni8","gfnis8")):
            for m in mats:
                cls=classification(m);raw=ir(source(name,m));new=build(raw)
                assert len(new)-len(raw)=={1:-7,2:-3,3:5}[cls]*16
                assert paths["special"].stat().st_size<paths["compact"].stat().st_size
                for i,n in [(0,0),(9,2),(0,1),(0,2),(0,3),(0,64),(MAX-17,MAX),(MAX,MAX),(17,91)]:
                    x=rng.getrandbits(64);k=max(0,n-i);y=x
                    for _ in range(k):y=oracle(y,m)
                    assert power(x,m,k)==y
                    want=0,pack(y,max(i,n))
                    for p in paths.values():assert run(p,pack(x,i,n))==want,(m,i,n,p)
                    cases+=1
                for i,n in [(0,MAX),(1,MAX),(0,1<<63),(0,(1<<63)-1),(0,(1<<63)+1),(MAX,0)]:
                    x=rng.getrandbits(64);want=0,pack(power(x,m,max(0,n-i)),max(i,n))
                    for k in ("compact","special"):assert run(paths[k],pack(x,i,n))==want
                    huge+=1
                for payload in (b"",pack(7),pack(7,1)):
                    for p in paths.values():assert run(p,payload)==(74,b"")
        print("GFNI_SPECIAL_BOUNDARY",len(mats),"matrices",cases,"bounded triples",huge,"huge pairs PASS",flush=True)
        # Arbitrary non-special matrices must pass unchanged.
        rejected=0
        for _ in range(40):
            m=rng.getrandbits(64)
            if classification(m):continue
            raw=ir(source("gfni8",m));new=build(raw);assert new==raw
            x=rng.getrandbits(64);want=0,pack(power(x,m,13),13)
            for p in paths.values():assert run(p,pack(x,0,13))==want
            rejected+=1
        fixtures=[
            (source("gfni8","input64"),[7,0,2,IDENT,IDENT],(0,pack(7,2)),False),
            (source("gfni8",IDENT).replace("i=i+1","i=i+2"),[7,0,2],(0,pack(7,2)),False),
            (source("gfni8",IDENT).replace("set i=i+1","write64 x\nset i=i+1"),[7,0,2],(0,pack(7,7,7,2)),False),
            (f"fn f(x,n)\nlet y=x\nlet i=0\nwhile i<n\nset y=gfni8(y,{IDENT})\nset i=i+1\nend\nreturn y\nend\nwrite64 f(7,3)\nexit 0\n",[],(0,pack(7)),False),
            (f"let x=7\nlet i=0\nlet n=3\nif input64==1\nwhile i<n\nset x=gfni8(x,{IDENT})\nset i=i+1\nend\nelse\nset x=19\nend\nwrite64 x\nwrite64 i\nexit 0\n",[0],(0,pack(19,0)),True),
            (f"let x=7\nlet i=0\nlet n=3\nif input64==1\nwhile i<n\nset x=gfni8(x,{IDENT})\nset i=i+1\nend\nelse\nset x=19\nend\nwrite64 x\nwrite64 i\nexit 0\n",[1],(0,pack(7,3)),True),
            (f"let x=7\nlet i=0\nlet n=3\nlet j=0\nlet m=5\nwhile j<m\nset i=0\nwhile i<n\nset x=gfnis8(x,0)\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nwrite64 i\nexit 0\n",[],(0,pack(0,3)),True),
        ]
        for src,v,w,changed in fixtures:
            raw=ir(src);new=build(raw);assert (raw!=new)==changed
            for p in paths.values():assert run(p,pack(*v))==w,(src,w)
        pre=[(1,7),(7,0),(1,0),(7,1),(1,1),(7,2)]
        def loop(h,m):
            return [(6,1),(6,2),(12,0),(15,h+13),(6,0),(1,m),(30,0),(8,0),
                    (6,1),(1,1),(2,0),(8,1),(16,h)]
        tail=[(6,0)]+[(1,0),(2,0)]*4083+[(9,0),(6,1),(9,0),(1,0),(10,0)]
        inv=0x8040201008040201
        for m,changed in ((IDENT,True),(0,True),(inv,False)):
            raw=framed([],[],pre+loop(len(pre),m)+tail)
            assert len(pre+loop(len(pre),m)+tail)==8191
            new=build(raw);assert (raw!=new)==changed
            want=0,pack(oracle(7,m),1)
            for p in paths.values():assert run(p,b"")==want
        h=len(pre)+1
        raw=framed([],[],pre+[(16,h+4)]+loop(h,IDENT)+[(6,0),(9,0),(1,0),(10,0)])
        assert build(raw)==raw
        print("GFNI_SPECIAL_HOLDOUT",rejected,"non-special",len(fixtures),"programs",4,"capacity/entry cases PASS",flush=True)
        for mode,name in enumerate(("gfni8","gfnis8")):
            for m in (IDENT,0,inv):
                build(ir(source(name,m)))
                x=MAX;n=100000;payload=pack(x,0,n);want=0,pack(power(x,m,n),n)
                samples={k:[] for k in paths}
                for _ in range(31):
                    order=list(paths);rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                        assert actual==want;samples[k].append(elapsed)
                print("GFNI_SPECIAL_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                    "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                    "mode":mode,"class":classification(m),"iterations":n,
                    "bytes":{k:p.stat().st_size for k,p in paths.items()},
                    "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MATRIX_RECURRENCE NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

"""Constant GF(2) matrix recurrence: independent column-power oracle."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
from test_bootstrap_gfni import oracle
ROOT=pathlib.Path(__file__).parent

def apply_byte(x,cols):
    result=0
    for j,c in enumerate(cols):
        if x>>j&1:result^=c
    return result

def power(x,m,k):
    # Independent column-vector representation, not emitted packed-row squaring.
    cols=tuple(oracle(1<<j,m)&255 for j in range(8))
    while k:
        if k&1:
            x=sum(apply_byte((x>>(8*j))&255,cols)<<(8*j) for j in range(8))
        cols=tuple(apply_byte(c,cols) for c in cols)
        k>>=1
    return x

def expansion(m):
    # Independent column representation detects exact repeated square.
    cols=tuple(oracle(1<<j,m)&255 for j in range(8))
    seen=[]
    while len(seen)<64:
        if cols in seen:return 17*len(seen)-2
        seen.append(cols)
        cols=tuple(apply_byte(c,cols) for c in cols)
    return 1085

def source(name,m):
    return f"""let x=input64
let i=input64
let n=input64
while i<n
set x={name}(x,{m})
set i=i+1
end
write64 x
write64 i
exit 0
"""

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0x6F4147)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";engines={}
        for name in ("parse_bootstrap_gfni","emit_bootstrap_gfni","rewrite_gfni_power","rewrite_gfni_power_compact"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        parser,emit,old,rw=engines.values();seed=t/"seed"
        subprocess.run([cc,ROOT/"rewrite_gfni_power_compact.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parser,tok);assert st==0,(st,s[:120]);return data
        def elf(data):
            st,b=run(emit,data);assert st==0 and b[:4]==b"\x7fELF",(st,data[:80]);return b
        base=t/"base";fast=t/"fast";unrolled=t/"unrolled"
        def build(data):
            a=elf(data)
            st,new=run(rw,data);assert st==0 and run(seed,data)==(0,new)
            b=elf(new)
            assert run(rw,new)==(0,new)
            st,wide=run(old,data);assert st==0
            c=elf(wide)
            for p,blob in ((base,a),(fast,b),(unrolled,c)):p.write_bytes(blob);p.chmod(0o700)
            return new,a,b
        ident=0x0102040810204080
        mats=[0,MAX,ident,0x8040201008040201,1,1<<63,0x0123456789abcdef,0x0204081020408000]
        mats += [rng.getrandbits(64) for _ in range(32)]
        cases=huge=0
        for mode,name in enumerate(("gfni8","gfnis8")):
            for m in mats:
                raw=ir(source(name,m));new,a,b=build(raw)
                assert new!=raw and len(new)-len(raw)==expansion(m)*16
                assert fast.stat().st_size<=unrolled.stat().st_size
                for i,n in [(0,0),(9,2),(0,1),(0,2),(0,63),(0,64),(MAX-17,MAX),(MAX,MAX),
                            (17,91),(rng.randrange(100),128)]:
                    x=rng.getrandbits(64);k=max(0,n-i);y=x
                    for _ in range(k):y=oracle(y,m)
                    assert power(x,m,k)==y
                    want=0,pack(y,max(i,n));payload=pack(x,i,n)
                    assert run(base,payload)==run(unrolled,payload)==run(fast,payload)==want,(mode,m,i,n)
                    cases+=1
                for i,n in [(0,MAX),(1,MAX),(0,1<<63),(0,(1<<63)-1),(0,(1<<63)+1),(MAX,0),
                            (rng.randrange(1<<63),rng.randrange(1<<63,MAX+1))]:
                    x=rng.getrandbits(64);want=0,pack(power(x,m,max(0,n-i)),max(i,n))
                    assert run(unrolled,pack(x,i,n))==run(fast,pack(x,i,n))==want,(mode,m,i,n)
                    huge+=1
                for payload in (b"",pack(7),pack(7,1)):
                    assert run(base,payload)==run(unrolled,payload)==run(fast,payload)==(74,b"")
        print("GFNI_COMPACT_BOUNDARY",cases,"bounded pairs",huge,"huge cases PASS",flush=True)
        changed=[
            (f"fn f(x)\nreturn x+1\nend\nlet x=f(input64)\nlet i=0\nlet n=9\nwhile i<n\nset x=gfni8(x,{ident})\nset i=i+1\nend\nwrite64 f(x)\nexit 0\n",[7],(0,pack(9))),
            (f"let x=7\nlet i=0\nlet n=3\nif input64==1\nwhile i<n\nset x=gfni8(x,{ident})\nset i=i+1\nend\nelse\nset x=19\nend\nwrite64 x\nwrite64 i\nexit 0\n",[0],(0,pack(19,0))),
            (f"let x=7\nlet i=0\nlet n=3\nif input64==1\nwhile i<n\nset x=gfni8(x,{ident})\nset i=i+1\nend\nelse\nset x=19\nend\nwrite64 x\nwrite64 i\nexit 0\n",[1],(0,pack(7,3))),
            (f"let x=7\nlet i=0\nlet n=3\nlet j=0\nlet m=5\nwhile j<m\nset i=0\nwhile i<n\nset x=gfnis8(x,{ident})\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nwrite64 i\nexit 0\n",[],(0,pack(7,3))),
        ]
        unchanged=[
            (source("gfni8","input64"),[7,0,2,ident,ident],(0,pack(7,2))),
            (source("gfni8",ident).replace("i=i+1","i=i+2"),[7,0,2],(0,pack(7,2))),
            (source("gfni8",ident).replace("set i=i+1","write64 x\nset i=i+1"),[7,0,2],(0,pack(7,7,7,2))),
            (f"fn f(x,n)\nlet y=x\nlet i=0\nwhile i<n\nset y=gfni8(y,{ident})\nset i=i+1\nend\nreturn y\nend\nwrite64 f(7,3)\nexit 0\n",[],(0,pack(7))),
        ]
        for fixtures,expected in ((changed,True),(unchanged,False)):
            for src,v,w in fixtures:
                raw=ir(src);new,a,b=build(raw);assert (raw!=new)==expected
                for p in (base,unrolled,fast):assert run(p,pack(*v))==w,(src,w)
        # All eight identity loops now fit in compact mode; old mode admits seven.
        pre=[(1,7),(7,0),(1,0),(7,1),(1,1),(7,2)]
        def loop(h):
            return [(6,1),(6,2),(12,0),(15,h+13),(6,0),(1,ident),(30,0),(8,0),
                    (6,1),(1,1),(2,0),(8,1),(16,h)]
        body=pre[:]
        for _ in range(8):
            body.extend([(1,0),(8,1)])
            body.extend(loop(len(body)))
        body.extend([(6,0),(9,0),(6,1),(9,0),(1,0),(10,0)])
        raw=framed([],[],body);new,a,b=build(raw)
        assert len(new)-len(raw)==8*expansion(ident)*16
        assert run(base,b"")==run(fast,b"")== (0,pack(7,1))
        # A full original module has no expansion budget, even for identity.
        full=pre+loop(len(pre))+[(6,0)]+[(1,0),(2,0)]*4083+[(9,0),(6,1),(9,0),(1,0),(10,0)]
        assert len(full)==8191,len(full)
        raw=framed([],[],full);new,a,b=build(raw)
        assert new==raw and a==b
        assert run(base,b"")==run(fast,b"")== (0,pack(7,1))
        # Interior branch entry must inhibit rewriting, even for dead code.
        h=len(pre)+1
        raw=framed([],[],pre+[(16,h+4)]+loop(h)+[(6,0),(9,0),(1,0),(10,0)])
        new,a,b=build(raw);assert new==raw and a==b
        print("GFNI_COMPACT_HOLDOUT",len(changed),"changed",len(unchanged)+1,"exact fallbacks",2,"capacity cases PASS",flush=True)
        m=0x0123456789abcdef
        for mode,name in enumerate(("gfni8","gfnis8")):
            new,a,b=build(ir(source(name,m)))
            for n in (100,100000):
                x=MAX;payload=pack(x,0,n);want=0,pack(power(x,m,n),n)
                paths={"base":base,"unrolled":unrolled,"compact":fast};samples={k:[] for k in paths}
                for _ in range(31):
                    order=list(paths);rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                        assert actual==want;samples[k].append(elapsed)
                print("GFNI_COMPACT_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                    "cc":os.environ.get("CC","unknown"),"mode":mode,
                    "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                    "iterations":n,"bytes":{k:p.stat().st_size for k,p in paths.items()},
                    "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("RUNTIME_MATRIX_POWER NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

"""Independent fast-doubling oracle for a guarded matrix-power IR rewrite."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
from test_full_bootstrap_slice import framed
ROOT=pathlib.Path(__file__).parent
SOURCE="""let a=input64
let b=input64
let t=input64
let i=input64
let n=input64
while i<n
set t=a+b
set a=b
set b=t
set i=i+1
end
write64 a
write64 b
write64 t
write64 i
exit 0
"""

def fib(k):
    # Independent fast doubling, not the symmetric-matrix algorithm emitted.
    a,b=0,1
    for bit in bin(k)[2:]:
        c=(a*((2*b-a)&MAX))&MAX
        d=(a*a+b*b)&MAX
        a,b=(c,d) if bit=="0" else (d,(c+d)&MAX)
    return a,b

def oracle(a,b,t,i,n):
    k=max(0,n-i)
    if k:
        fk,fn=fib(k)
        a,b=(((fn-fk)*a+fk*b)&MAX,(fk*a+fn*b)&MAX)
        t=b
        i=n
    return 0,pack(a,b,t,i)

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB12A332)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";emit=bundle/"emit_bootstrap_module"
        src=ROOT/"rewrite_fibonacci_loop.stc";rw=t/"rewrite";seed=t/"seed"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,rw],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,s);return data
        base=t/"base";fast=t/"fast"
        def build(data):
            st,a=run(emit,data);assert st==0
            st,new=run(rw,data);assert st==0 and run(seed,data)==(0,new)
            st,b=run(emit,new);assert st==0,(st,new[:160])
            for p,blob in ((base,a),(fast,b)):
                assert blob[:4]==b"\x7fELF";p.write_bytes(blob);p.chmod(0o700)
            return new,a,b
        data=ir(SOURCE);new,a,b=build(data)
        assert new!=data and run(rw,new)==(0,new)
        cases=huge=0
        for a,b in [(0,1),(1,0),(0,0),(MAX,MAX),(MAX,1),(1<<63,1<<63)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(50)]:
            for i,n in [(0,0),(5,0),(0,1),(0,2),(0,63),(0,64),(0,65),(MAX-10,MAX),(MAX,MAX)]+[(i,i+rng.randrange(200)) for i in [rng.randrange(1000) for _ in range(6)]]:
                temp=rng.getrandbits(64);payload=pack(a,b,temp,i,n)
                want=oracle(a,b,temp,i,n)
                assert run(base,payload)==run(fast,payload)==want,(a,b,i,n)
                cases+=1
            for i,n in [(0,MAX),(1,MAX),(0,1<<63),(0,(1<<63)-1),(0,(1<<63)+1),(MAX-1,MAX),(MAX,0),(1,1<<63)]+[(rng.randrange(1<<63),rng.randrange(1<<63,MAX+1)) for _ in range(8)]:
                temp=rng.getrandbits(64)
                assert run(fast,pack(a,b,temp,i,n))==oracle(a,b,temp,i,n)
                huge+=1
        for k in range(5):
            assert run(base,pack(*range(k)))==run(fast,pack(*range(k)))==(74,b"")
        print("FIBONACCI_BOUNDARY",cases,"paired bounded",huge,"huge exponent cases PASS",flush=True)
        good=[
            ("fn add(a,b)\nreturn a+b\nend\nfn f(n)\nlet a=0\nlet b=1\nlet t=19\nlet i=0\nwhile i<n\nset t=a+b\nset a=b\nset b=t\nset i=i+1\nend\nreturn add(a,b)+t+i\nend\nwrite64 f(9)+add(2,3)\nexit 0\n",[],(0,pack(34+55+55+9+5))),
            ("let a=0\nlet b=1\nlet t=9\nlet i=0\nlet n=5\nwhile i<n\nset t=a+b\nset a=b\nset b=t\nset i=i+1\nend\nset i=0\nwhile i<n\nset t=a+b\nset a=b\nset b=t\nset i=i+1\nend\nwrite64 a\nwrite64 b\nwrite64 t\nexit 0\n",[],(0,pack(55,89,89))),
            ("let a=0\nlet b=1\nlet t=9\nlet i=0\nlet n=5\nlet j=0\nlet m=2\nwhile j<m\nset i=0\nwhile i<n\nset t=a+b\nset a=b\nset b=t\nset i=i+1\nend\nset j=j+1\nend\nwrite64 a\nwrite64 b\nwrite64 t\nexit 0\n",[],(0,pack(55,89,89))),
            ("let a=0\nlet b=1\nlet t=9\nlet i=0\nlet n=5\nif input64==1\nwhile i<n\nset t=a+b\nset a=b\nset b=t\nset i=i+1\nend\nend\nwrite64 a\nwrite64 b\nwrite64 t\nexit 0\n",[0],(0,pack(0,1,9))),
        ]
        for s,values,want in good:
            data=ir(s);new,a,b=build(data);assert new!=data
            assert run(base,pack(*values))==run(fast,pack(*values))==want
        unchanged=[
            SOURCE.replace("set t=a+b","set t=a-b"),
            SOURCE.replace("set a=b","set a=t"),
            SOURCE.replace("set t=a+b","set t=a+a"),
            SOURCE.replace("set b=t","set b=a"),
            SOURCE.replace("set i=i+1","set i=i+2"),
            SOURCE.replace("set t=a+b","set t=a+b\nwrite64 t"),
            SOURCE.replace("while i<n","while i<b"),
            SOURCE.replace("set t=a+b","set t=a+input64"),
        ]
        for s in unchanged:
            data=ir(s);new,a,b=build(data);assert data==new and a==b
        # Capacity limit: helper requires one additional function and 112+9 IR.
        pre=[(1,0),(7,0),(1,1),(7,1),(1,19),(7,2),(1,0),(7,3),(1,7),(7,4)]
        def loop(h):
            return [(6,3),(6,4),(12,0),(15,h+17),(6,0),(6,1),(2,0),(8,2),
                    (6,1),(8,0),(6,2),(8,1),(6,3),(1,1),(2,0),(8,3),(16,h)]
        funcs=[(0,[(1,j),(18,0)]) for j in range(64)]
        data=framed([],funcs,pre+loop(128+len(pre))+[(17,63),(9,0),(1,0),(10,0)])
        new,a,b=build(data);assert new==data and a==b
        tail=[(1,0)]+[(1,0),(2,0)]*4081+[(10,0)]
        assert len(pre+loop(len(pre))+tail)==8191
        data=framed([],[],pre+loop(len(pre))+tail)
        new,a,b=build(data);assert new==data and a==b
        h=len(pre)+1
        data=framed([],[],pre+[(16,h+4)]+loop(h)+[(1,0),(10,0)])
        new,a,b=build(data);assert new==data and a==b
        print("FIBONACCI_HOLDOUT",len(good),"changed programs",len(unchanged)+3,"exact fallbacks PASS",flush=True)
        new,a,b=build(ir(SOURCE))
        for n in (1000,1000000):
            payload=pack(MAX,MAX-1,19,0,n);want=oracle(MAX,MAX-1,19,0,n)
            paths={"base":base,"fibonacci":fast};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("FIBONACCI_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "iterations":n,"bytes":{"base":len(a),"fibonacci":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MATRIX_RECURRENCE NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

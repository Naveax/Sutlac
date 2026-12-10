"""Indexed XOR range elimination, with independent prefix oracle and native tests."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
from test_full_bootstrap_slice import framed
ROOT=pathlib.Path(__file__).parent
SOURCE="""let x=input64
let i=input64
let n=input64
while i<n
set x=x^i
set i=i+1
end
write64 x
write64 i
exit 0
"""
def prefix(t):
    return (0,t-1,1,t)[t%4]
def oracle(x,i,n):
    if i<n:return 0,pack(x^prefix(n)^prefix(i),n)
    return 0,pack(x,i)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB12A334)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";emit=bundle/"emit_bootstrap_module"
        src=ROOT/"rewrite_xor_series.stc";rw=t/"rewrite";seed=t/"seed";old=t/"old";strength=t/"strength"
        for file,out in [(src,rw),(ROOT/"rewrite_affine_series.stc",old),(ROOT/"emit_bootstrap_strength.stc",strength)]:
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,file,out],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,s);return data
        base=t/"base";fast=t/"fast";opt=t/"opt"
        def build(data):
            st,a=run(emit,data);assert st==0
            st,new=run(rw,data);assert st==0 and run(seed,data)==(0,new)
            st,b=run(emit,new);assert st==0
            st,c=run(strength,new);assert st==0
            for p,blob in ((base,a),(fast,b),(opt,c)):
                assert blob[:4]==b"\x7fELF";p.write_bytes(blob);p.chmod(0o700)
            return new,a,b,c
        data=ir(SOURCE);new,a,b,c=build(data)
        assert new!=data and run(old,data)==(0,data) and run(rw,new)==(0,new)
        cases=huge=0
        for i in list(range(64))+list(range(MAX-63,MAX+1))+[rng.randrange(MAX-128) for _ in range(64)]:
            for n in [max(0,i-1),i]+[i+j for j in (1,2,3,4,7,15,63) if i+j<=MAX]:
                x=rng.getrandbits(64);payload=pack(x,i,n)
                # Bounded cases use an independently iterated XOR as well.
                expected=x
                for j in range(i,n):expected^=j
                want=0,pack(expected,max(i,n))
                assert oracle(x,i,n)==want
                for p in (base,fast,opt):assert run(p,payload)==want,(i,n,p)
                cases+=1
        for i in [0,1,2,3,1<<63,MAX-3,MAX-2,MAX-1,MAX]+[rng.getrandbits(64) for _ in range(256)]:
            for n in [MAX,MAX-1,1<<63,(1<<63)+1,rng.getrandbits(64)]:
                x=rng.getrandbits(64);payload=pack(x,i,n);want=oracle(x,i,n)
                assert run(fast,payload)==run(opt,payload)==want,(i,n)
                huge+=1
        for k in range(3):
            for p in (base,fast,opt):assert run(p,pack(*range(k)))==(74,b"")
        print("XOR_SERIES_BOUNDARY",cases,"three-way bounded",huge,"huge cases PASS",flush=True)
        good=[
            ("let x=0\nlet i=0\nlet n=7\nwhile i<n\nset x=x^i\nset i=i+1\nend\nset i=0\nwhile i<n\nset x=x+i\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(28))),
            ("let x=7\nlet i=0\nlet n=5\nlet j=0\nlet m=3\nwhile j<m\nset i=0\nwhile i<n\nset x=x^i\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(3))),
            ("fn inc(a)\nreturn a+1\nend\nlet x=0\nlet i=0\nlet n=7\nif input64==1\nwhile i<n\nset x=x^i\nset i=i+1\nend\nend\nwrite64 inc(x)\nexit 0\n",[1],(0,pack(8))),
        ]
        for s,v,w in good:
            data=ir(s);new,*_=build(data);assert new!=data
            for p in (base,fast,opt):assert run(p,pack(*v))==w
        # Legacy series transformations stay byte-identical at the IR boundary.
        for expr in ("x+7","x-7","x^7","x+i","x-i","x+n"):
            data=ir(SOURCE.replace("x^i",expr));new,*_=build(data);assert run(old,data)==(0,new)
        unchanged=[
            SOURCE.replace("set i=i+1","set i=i+2"),
            SOURCE.replace("set x=x^i","set x=x^i\nwrite64 x"),
            SOURCE.replace("set x=x^i","set x=x^input64"),
            "fn f(n)\nlet x=0\nlet i=0\nwhile i<n\nset x=x^i\nset i=i+1\nend\nreturn x\nend\nwrite64 f(7)\nexit 0\n",
        ]
        for s in unchanged:
            data=ir(s);new,a,b,c=build(data);assert data==new and a==b
        pre=[(1,0),(7,0),(1,0),(7,1),(1,7),(7,2)]
        loop=[(6,1),(6,2),(12,0),(15,19),(6,0),(6,1),(5,0),(8,0),
              (6,1),(1,1),(2,0),(8,1),(16,6)]
        tail=[(1,0)]+[(1,0),(2,0)]*4085+[(10,0)]
        assert len(pre+loop+tail)==8191
        data=framed([],[],pre+loop+tail)
        new,a,b,c=build(data);assert new==data and a==b
        # Interior entry forbids removing an independently reachable update.
        loop[3]=(15,20);loop[-1]=(16,7)
        data=framed([],[],pre+[(16,11)]+loop+[(1,0),(10,0)])
        new,a,b,c=build(data);assert new==data and a==b
        print("XOR_SERIES_HOLDOUT",len(good),"changed",len(unchanged)+2,"exact fallbacks",6,"legacy identities PASS",flush=True)
        new,a,b,c=build(ir(SOURCE))
        for n in (1000,1000000):
            payload=pack(MAX,0,n);want=oracle(MAX,0,n)
            paths={"base":base,"xor_series":fast,"strength":opt};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("XOR_SERIES_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "iterations":n,"bytes":{"base":len(a),"xor_series":len(b),"strength":len(c)},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

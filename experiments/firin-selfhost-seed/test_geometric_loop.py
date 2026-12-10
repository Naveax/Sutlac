"""Independent geometric rewrite oracle, verification before and after IR pass."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
from test_full_bootstrap_slice import framed
ROOT=pathlib.Path(__file__).parent

def source(factor):
    return f"""let x=input64
let i=input64
let n=input64
let c=input64
while i<n
set x=x*{factor}
set i=i+1
end
write64 x
write64 i
exit 0
"""
def oracle(x,i,n,c):
    return 0,pack((x*pow(c,max(0,n-i),1<<64))&MAX,max(i,n))

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB12A331)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";emit=bundle/"emit_bootstrap_module"
        src=ROOT/"rewrite_geometric_loop.stc";rw=t/"rewrite";seed=t/"seed"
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
        cases=huge=0
        factors=[0,1,2,3,4,7,8,127,1<<31,1<<63,MAX-1,MAX]+[rng.getrandbits(64) for _ in range(24)]
        for c in factors:
            for literal in (False,True):
                data=ir(source(str(c) if literal else "c"));new,a,b=build(data);assert new!=data
                assert run(rw,new)==(0,new),"second rewrite must be idempotent"
                for i,n in [(0,0),(5,0),(0,1),(0,2),(0,63),(0,64),(0,65),(MAX-10,MAX),
                            (MAX,MAX)]+[(i,i+rng.randrange(200)) for i in [rng.randrange(1000) for _ in range(4)]]:
                    x=rng.getrandbits(64);payload=pack(x,i,n,c)
                    assert run(base,payload)==run(fast,payload)==oracle(x,i,n,c)
                    cases+=1
                for i,n in [(0,MAX),(1,MAX),(0,1<<63),(0,(1<<63)-1),(0,(1<<63)+1),(MAX-1,MAX),
                            (MAX,0),(1,1<<63)]+[(rng.randrange(1<<63),rng.randrange(1<<63,MAX+1)) for _ in range(6)]:
                    x=rng.getrandbits(64);assert run(fast,pack(x,i,n,c))==oracle(x,i,n,c)
                    huge+=1
                for payload in (b"",pack(1),pack(1,2),pack(1,2,3)):
                    assert run(base,payload)==run(fast,payload)==(74,b"")
        print("GEOMETRIC_BOUNDARY",cases,"paired bounded",huge,"huge exponent cases PASS",flush=True)
        good=[
            ("fn f(n,c)\nlet x=7\nlet i=0\nwhile i<n\nset x=x*c\nset i=i+1\nend\nreturn x+i\nend\nwrite64 f(17,3)\nexit 0\n",[],(0,pack((7*pow(3,17)+17)&MAX))),
            ("fn a(x)\nreturn x+1\nend\nfn b(n,c)\nlet x=a(7)\nlet i=0\nwhile i<n\nset x=x*c\nset i=i+1\nend\nreturn a(x)\nend\nwrite64 b(9,3)+a(5)\nexit 0\n",[],(0,pack((8*pow(3,9)+7)&MAX))),
            ("let x=1\nlet i=0\nlet n=5\nwhile i<n\nset x=x*3\nset i=i+1\nend\nset i=0\nwhile i<n\nset x=x*7\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(pow(21,5)))),
            ("let x=7\nlet i=0\nlet n=3\nlet j=0\nlet m=4\nwhile j<m\nset i=0\nwhile i<n\nset x=x*3\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(7*pow(3,12)))),
            ("let x=7\nlet i=0\nlet n=9\nwhile i<n\nset x=x*n\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(7*pow(9,9)))),
        ]
        for s,values,want in good:
            new,a,b=build(ir(s));assert a!=b
            assert run(base,pack(*values))==run(fast,pack(*values))==want
        unchanged=[
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x*i\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x*x\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x*3\nset i=i+2\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x+3\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x*input64\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x*3\nwrite64 x\nset i=i+1\nend\nexit 0\n",
        ]
        for s in unchanged:
            data=ir(s);new,a,b=build(data);assert data==new and a==b
        # All 64 original function IDs remain usable when no helper slot is free.
        funcs=[(0,[(1,j),(18,0)]) for j in range(64)]
        start=128;pre=[(1,1),(7,0),(1,0),(7,1),(1,7),(7,2)]
        h=start+len(pre)
        loop=[(6,1),(6,2),(12,0),(15,h+13),(6,0),(1,3),(4,0),(8,0),(6,1),(1,1),(2,0),(8,1),(16,h)]
        tail=[(17,63),(9,0),(1,0),(10,0)]
        data=framed([],funcs,pre+loop+tail);new,a,b=build(data);assert new==data and a==b
        # No room for helper even though original loop is valid.
        h=6;loop[3]=(15,19);loop[-1]=(16,6)
        tail=[(1,0)]+[(1,0),(2,0)]*4085+[(10,0)]
        data=framed([],[],pre+loop+tail);new,a,b=build(data);assert new==data and a==b
        # Legal interior branch prohibits removing the independently reachable statement.
        data=framed([],[],pre+[(16,11),(6,1),(6,2),(12,0),(15,20),(6,0),(1,3),(4,0),(8,0),(6,1),(1,1),(2,0),(8,1),(16,7),(1,0),(10,0)])
        new,a,b=build(data);assert new==data and a==b
        print("GEOMETRIC_HOLDOUT",len(good),"changed programs",len(unchanged)+3,"exact fallbacks PASS",flush=True)
        for c in (3,MAX,0):
            new,a,b=build(ir(source("c")));x=MAX;i=0;n=1000000;payload=pack(x,i,n,c);want=oracle(x,i,n,c)
            samples={"base":[],"geometric":[]};paths={"base":base,"geometric":fast}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("GEOMETRIC_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "factor":c,"iterations":n,"bytes":{"base":len(a),"geometric":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_RECURRENCE NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

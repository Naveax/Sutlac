"""Guarded multiply-add recurrence: independent matrix oracle, native differential."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
from test_full_bootstrap_slice import framed
ROOT=pathlib.Path(__file__).parent

def source(c="c",d="d"):
    return f"""let x=input64
let i=input64
let n=input64
let c=input64
let d=input64
while i<n
set x=x*{c}+{d}
set i=i+1
end
write64 x
write64 i
exit 0
"""
def mul(a,b):
    return tuple(sum(a[2*i+k]*b[2*k+j] for k in range(2))&MAX for i in range(2) for j in range(2))
def oracle(x,i,n,c,d):
    # Independent left-to-right generic 2x2 power, unlike emitted pair composition.
    m=(c,d,0,1);res=(1,0,0,1)
    for bit in bin(max(0,n-i))[2:]:
        res=mul(res,res)
        if bit=="1":res=mul(res,m)
    return 0,pack((res[0]*x+res[1])&MAX,max(i,n))

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB12A333)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";emit=bundle/"emit_bootstrap_module"
        src=ROOT/"rewrite_affine_recurrence.stc";rw=t/"rewrite";seed=t/"seed"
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
        vals=[0,1,2,3,127,1<<31,1<<63,MAX-1,MAX]
        pairs=[(c,d) for c in vals for d in vals]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(30)]
        cases=huge=0
        for c,d in pairs:
            for ctext,dtext in [(str(c),str(d)),("c","d"),(str(c),"d"),("c",str(d))]:
                data=ir(source(ctext,dtext));new,a,b=build(data)
                assert new!=data and run(rw,new)==(0,new)
                for i,n in [(0,0),(5,0),(0,1),(0,2),(0,63),(0,64),(MAX-10,MAX),
                            (MAX,MAX)]+[(i,i+rng.randrange(200)) for i in [rng.randrange(1000) for _ in range(3)]]:
                    x=rng.getrandbits(64);payload=pack(x,i,n,c,d)
                    assert run(base,payload)==run(fast,payload)==oracle(x,i,n,c,d)
                    cases+=1
                for i,n in [(0,MAX),(1,MAX),(0,1<<63),(0,(1<<63)-1),(0,(1<<63)+1),(MAX-1,MAX)]:
                    x=rng.getrandbits(64)
                    assert run(fast,pack(x,i,n,c,d))==oracle(x,i,n,c,d)
                    huge+=1
        for k in range(5):
            assert run(base,pack(*range(k)))==run(fast,pack(*range(k)))==(74,b"")
        print("AFFINE_RECURRENCE_BOUNDARY",cases,"paired bounded",huge,"huge exponent cases PASS",flush=True)
        good=[
            ("fn inc(a)\nreturn a+1\nend\nfn f(n,c,d)\nlet x=inc(7)\nlet i=0\nwhile i<n\nset x=x*c+d\nset i=i+1\nend\nreturn inc(x)\nend\nwrite64 f(3,2,1)+inc(3)\nexit 0\n",[],(0,pack(76))),
            ("let x=1\nlet i=0\nlet n=3\nwhile i<n\nset x=x*2+1\nset i=i+1\nend\nset i=0\nwhile i<n\nset x=x*3+2\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(431))),
            ("let x=1\nlet i=0\nlet n=3\nwhile i<n\nset x=x*n+n\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(66))),
            ("let x=1\nlet i=0\nlet n=3\nlet j=0\nlet m=2\nwhile j<m\nset i=0\nwhile i<n\nset x=x*2+1\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(127))),
        ]
        for s,values,want in good:
            data=ir(s);new,a,b=build(data);assert new!=data
            assert run(base,pack(*values))==run(fast,pack(*values))==want,(s,want)
        unchanged=[
            source().replace("x*c+d","x*c+i"),source().replace("x*c+d","x*x+d"),
            source().replace("x*c+d","x*c+x"),source().replace("x*c+d","x*i+d"),
            source().replace("x*c+d","x*c-d"),source().replace("x*c+d","x*c+input64"),
            source().replace("set i=i+1","set i=i+2"),
            source().replace("set i=i+1","write64 x\nset i=i+1"),
        ]
        for s in unchanged:
            data=ir(s);new,a,b=build(data);assert data==new and a==b
        pre=[(1,1),(7,0),(1,0),(7,1),(1,7),(7,2),(1,3),(7,3),(1,9),(7,4)]
        def loop(h):
            return [(6,1),(6,2),(12,0),(15,h+15),(6,0),(6,3),(4,0),(6,4),(2,0),(8,0),
                    (6,1),(1,1),(2,0),(8,1),(16,h)]
        funcs=[(0,[(1,j),(18,0)]) for j in range(64)]
        data=framed([],funcs,pre+loop(128+len(pre))+[(17,63),(9,0),(1,0),(10,0)])
        new,a,b=build(data);assert new==data and a==b
        tail=[(1,0)]+[(1,0),(2,0)]*4082+[(10,0)]
        assert len(pre+loop(len(pre))+tail)==8191
        data=framed([],[],pre+loop(len(pre))+tail);new,a,b=build(data);assert new==data and a==b
        h=len(pre)+1
        data=framed([],[],pre+[(16,h+4)]+loop(h)+[(1,0),(10,0)])
        new,a,b=build(data);assert new==data and a==b
        print("AFFINE_RECURRENCE_HOLDOUT",len(good),"changed programs",len(unchanged)+3,"exact fallbacks PASS",flush=True)
        new,a,b=build(ir(source()))
        for c,d in [(3,17),(MAX,MAX),(0,7)]:
            n=1000000;payload=pack(MAX,0,n,c,d);want=oracle(MAX,0,n,c,d)
            paths={"base":base,"affine_recurrence":fast};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("AFFINE_RECURRENCE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "factor":str(c),"bias":str(d),"iterations":n,"bytes":{"base":len(a),"affine_recurrence":len(b)},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MATRIX_RECURRENCE NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

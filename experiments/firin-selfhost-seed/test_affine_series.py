"""Closed-form runtime delta and index summation, with original-IR validation."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
from test_full_bootstrap_slice import framed
ROOT=pathlib.Path(__file__).parent

def source(op,index):
    return ("let x=input64\nlet i=input64\nlet n=input64\nlet c=input64\n"
            "while i<n\nset x=x"+op+("i" if index else "c")+
            "\nset i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0\n")
def oracle(op,index,x,i,n,c):
    k=max(0,n-i)
    d=k*(i+n-1)//2 if index else k*c
    if op=="+":x=(x+d)&MAX
    elif op=="-":x=(x-d)&MAX
    else:x^=c if k&1 else 0
    return 0,pack(x,max(i,n))

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xA30830)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";emit=bundle/"emit_bootstrap_module"
        rewrite=t/"series";seed=t/"seed";old=t/"old";src=ROOT/"rewrite_affine_series.stc"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,rewrite],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"rewrite_affine_loop.stc",old],check=True,timeout=65)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,s)
            return data
        base=t/"base";fast=t/"fast"
        def build(data):
            st,a=run(emit,data);assert st==0
            st,new=run(rewrite,data);assert st==0
            assert run(seed,data)==(0,new)
            st,b=run(emit,new);assert st==0,(st,new[:160])
            for path,blob in ((base,a),(fast,b)):
                assert blob[:4]==b"\x7fELF"
                path.write_bytes(blob);path.chmod(0o700)
            return new,a,b
        cases=huge=0
        for index in (False,True):
            for op in ("+-" if index else "+-^"):
                data=ir(source(op,index));new,a,b=build(data)
                assert new!=data and run(old,data)==(0,data)
                for _ in range(180):
                    i=rng.choice([0,1,MAX-200,rng.randrange(MAX-200)])
                    n=rng.choice([max(0,i-1),i,i+rng.randrange(200)])
                    x=rng.getrandbits(64);c=rng.getrandbits(64)
                    payload=pack(x,i,n,c);want=oracle(op,index,x,i,n,c)
                    assert run(base,payload)==run(fast,payload)==want,(op,index,i,n)
                    cases+=1
                for i,n in [(0,MAX),(1,MAX),(2,MAX),(0,1<<63),(1,1<<63),
                            (MAX-1,MAX),(MAX,MAX),(MAX,0)]+[(rng.randrange(1<<63),rng.randrange(1<<63,MAX+1)) for _ in range(100)]:
                    x=rng.getrandbits(64);c=rng.getrandbits(64)
                    assert run(fast,pack(x,i,n,c))==oracle(op,index,x,i,n,c),(op,index,i,n)
                    huge+=1
                for payload in (b"",pack(1),pack(1,2),pack(1,2,3)):
                    assert run(base,payload)==run(fast,payload)==(74,b"")
        print("SERIES_BOUNDARY",cases,"paired bounded inputs",huge,"closed-form huge inputs PASS",flush=True)
        good=[
            ("fn f(n,c)\nlet x=7\nlet i=0\nwhile i<n\nset x=x+c\nset i=i+1\nend\nreturn x+i\nend\nwrite64 f(17,3)\nexit 0\n",[],(0,pack(75))),
            ("let x=7\nlet i=0\nlet n=9\nwhile i<n\nset x=x+n\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(88))),
            ("let x=0\nlet i=0\nlet n=9\nwhile i<n\nset x=x+i\nset i=i+1\nend\nset i=0\nwhile i<n\nset x=x-i\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(0))),
            ("let x=0\nlet i=0\nlet n=5\nlet j=0\nlet m=3\nwhile j<m\nset i=0\nwhile i<n\nset x=x+i\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(30))),
            ("fn f(n,c)\nlet x=7\nlet i=0\nwhile i<n\nset x=x^c\nset i=i+1\nend\nreturn x\nend\nlet x=0\nlet i=0\nlet n=9\nwhile i<n\nset x=x+i\nset i=i+1\nend\nwrite64 f(x,11)\nexit 0\n",[],(0,pack(7))),
        ]
        for s,values,want in good:
            data=ir(s);new,a,b=build(data);assert new!=data
            assert run(base,pack(*values))==run(fast,pack(*values))==want
        bad=[
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x^i\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x+x\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "fn f(n)\nlet x=1\nlet i=0\nwhile i<n\nset x=x+i\nset i=i+1\nend\nreturn x\nend\nwrite64 f(7)\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nlet c=3\nwhile i<n\nset x=x+c\nset c=c+1\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x+i\nwrite64 x\nset i=i+1\nend\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x+i\nset i=i+2\nend\nwrite64 x\nexit 0\n",
        ]
        for s in bad:
            data=ir(s);new,a,b=build(data);assert new==data and a==b
        # Accepted literal path remains byte-identical to the old rewriter.
        for op in "+-^":
            data=ir(source(op,False).replace("x"+op+"c","x"+op+"7"))
            new,a,b=build(data);assert run(old,data)==(0,new)
        # Budget must reject the 19-op expansion when fewer than 19 slots remain.
        pre=[(1,0),(7,0),(1,0),(7,1),(1,7),(7,2)]
        loop=[(6,1),(6,2),(12,0),(15,19),(6,0),(6,1),(2,0),(8,0),
              (6,1),(1,1),(2,0),(8,1),(16,6)]
        tail=[(1,0)]+[(1,0),(2,0)]*4085+[(10,0)]
        data=framed([],[],pre+loop+tail)
        new,a,b=build(data);assert new==data and a==b
        print("SERIES_HOLDOUT",len(good),"changed programs",len(bad)+1,"exact fallbacks",3,"legacy byte identities PASS",flush=True)
        for index,op in [(False,"+"),(True,"+"),(True,"-")]:
            data=ir(source(op,index));new,a,b=build(data)
            x=MAX;i=0;n=1000000;c=0x123456789abcdef;payload=pack(x,i,n,c)
            want=oracle(op,index,x,i,n,c);paths={"base":base,"series":fast};samples={k:[] for k in paths}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("SERIES_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "index":index,"op":op,"iterations":n,"bytes":{"base":len(a),"series":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_LOOP_OPTIMIZER NOT_RUN; FROZEN_5X NOT_RUN")
if __name__=="__main__":main()

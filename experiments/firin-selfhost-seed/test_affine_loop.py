"""Verified IR-to-IR affine recurrence rewrite: independent exact oracle.

The rewriter is not an IR verifier. Original and transformed modules
must both pass the accepted native emitter before executing any ELF.
No frozen benchmark claim; enormous cases are correctness-only.
"""
import hashlib,json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_bootstrap_bundle_regression import stats
from test_full_bootstrap_slice import framed
ROOT=pathlib.Path(__file__).parent

def source(op,c):
    return f"""let x=input64
let i=input64
let n=input64
while i<n
set x=x{op}{c}
set i=i+1
end
write64 x
write64 i
exit 0
"""
def oracle(op,x,i,n,c):
    count=max(0,n-i)
    if op=="+":x=(x+count*c)&MAX
    elif op=="-":x=(x-count*c)&MAX
    else:x^=c if count&1 else 0
    return (0,pack(x,max(i,n)))

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB12A308)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        emitter=bundle/"emit_bootstrap_module"
        src=ROOT/"rewrite_affine_loop.stc";rewrite=t/"rewrite";seed=t/"seed"
        subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,rewrite],check=True,timeout=65)
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tokens=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tokens);assert st==0,(st,s)
            return data
        def transformed(data):
            # Fail closed: accepted emitter validates ALL original IR, even
            # dead branches. A malformed source never reaches the rewriter.
            st,original=run(emitter,data);assert st==0 and original[:4]==b"\x7fELF"
            st,new=run(rewrite,data);assert st==0
            assert run(seed,data)==(0,new)
            st,elf=run(emitter,new);assert st==0 and elf[:4]==b"\x7fELF"
            return new,original,elf
        def write(path,elf):
            path.write_bytes(elf);path.chmod(0o700)
        base=t/"base";fast=t/"fast"
        cases=huge=0
        for op in "+-^":
            for c in [0,1,3,127,1<<31,1<<63,MAX]+[rng.getrandbits(64) for _ in range(20)]:
                data=ir(source(op,c));new,a,b=transformed(data);assert new!=data
                write(base,a);write(fast,b)
                inputs=[(0,0),(5,0),(0,5),(0,1),(MAX-10,MAX),(MAX,MAX),(MAX,MAX-1)]
                inputs += [(i,i+rng.randrange(200)) for i in [rng.randrange(1000) for _ in range(5)]]
                for i,n in inputs:
                    x=rng.getrandbits(64);want=oracle(op,x,i,n,c)
                    assert run(base,pack(x,i,n))==run(fast,pack(x,i,n))==want
                    cases+=1
                for i,n in [(0,MAX),(1,MAX),(0,1<<63),(MAX-1,MAX)]:
                    x=rng.getrandbits(64);assert run(fast,pack(x,i,n))==oracle(op,x,i,n,c)
                    huge+=1
                for payload in [b"",pack(1),pack(1,2)]:
                    assert run(base,payload)==run(fast,payload)==(74,b"")
        print("AFFINE_BOUNDARY",cases,"paired bounded inputs",huge,"closed-form huge inputs PASS",flush=True)
        # Multiple transformed loops, outer loop reentry, conditional path,
        # and global IR target relocation across function and main bodies.
        good=[
            ("let x=1\nlet i=0\nlet n=9\nwhile i<n\nset x=x+3\nset i=i+1\nend\nset i=0\nwhile i<n\nset x=x^7\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(28^7))),
            ("fn f(n)\nlet x=9\nlet i=0\nwhile i<n\nset x=x-7\nset i=i+1\nend\nreturn x+i\nend\nwrite64 f(17)\nexit 0\n",[],(0,pack((9-7*17+17)&MAX))),
            ("let x=0\nlet i=0\nlet n=5\nlet j=0\nlet m=3\nwhile j<m\nset i=0\nwhile i<n\nset x=x+7\nset i=i+1\nend\nset j=j+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(105))),
            ("let x=3\nlet i=0\nlet n=7\nif input64==1\nwhile i<n\nset x=x^15\nset i=i+1\nend\nelse\nset x=17\nend\nwrite64 x\nexit 0\n",[1],(0,pack(12))),
            ("let x=3\nlet i=0\nlet n=7\nif input64==1\nwhile i<n\nset x=x^15\nset i=i+1\nend\nelse\nset x=17\nend\nwrite64 x\nexit 0\n",[0],(0,pack(17))),
        ]
        for s,v,w in good:
            data=ir(s);new,a,b=transformed(data);assert new!=data
            write(base,a);write(fast,b)
            assert run(base,pack(*v))==run(fast,pack(*v))==w
        # Unsupported patterns: aliases, writes/effects, nonunit increments,
        # different counter direction, multiplication, external entry.
        unchanged=[
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x*3\nset i=i+1\nend\nwrite64 x\nexit 0\n",
            "let x=1\nlet i=0\nlet n=7\nwhile i<n\nset x=x+3\nset i=i+2\nend\nwrite64 x\nexit 0\n",
            "let i=0\nlet n=7\nwhile i<n\nset i=i+3\nset i=i+1\nend\nexit 0\n",
            "let i=0\nlet n=7\nwhile i<n\nset n=n-1\nset i=i+1\nend\nexit 0\n",
            "let x=0\nlet i=0\nlet n=7\nwhile i<n\nset x=x+input64\nset i=i+1\nend\nexit 0\n",
            "let x=0\nlet i=0\nlet n=7\nwhile i<n\nset x=x+3\nwrite64 x\nset i=i+1\nend\nexit 0\n",
        ]
        for s in unchanged:
            data=ir(s);new,a,b=transformed(data);assert new==data and a==b
        # Legal nonstructured edge into the candidate's accumulator update:
        # the pass must not remove that independently reachable statement.
        raw=framed([],[],[(1,0),(7,0),(1,0),(7,1),(1,7),(7,2),(16,11),
            (6,1),(6,2),(12,0),(15,20),(6,0),(1,3),(2,0),(8,0),
            (6,1),(1,1),(2,0),(8,1),(16,7),(1,0),(10,0)])
        new,a,b=transformed(raw);assert new==raw and a==b
        # An almost-full module has no budget for XOR expansion.
        # Each ADD pair is a harmless expression in the final statement.
        prefix=[(1,0),(7,0),(1,0),(7,1),(1,7),(7,2)]
        loop=[(6,1),(6,2),(12,0),(15,19),(6,0),(1,3),(5,0),(8,0),
              (6,1),(1,1),(2,0),(8,1),(16,6)]
        tail=[(1,0)]+[(1,0),(2,0)]*4085+[(10,0)]
        assert len(prefix+loop+tail)==8191
        raw=framed([],[],prefix+loop+tail)
        new,a,b=transformed(raw);assert new==raw and a==b
        for raw in [pack(17),pack(0,65),framed([],[],[(16,MAX),(1,0),(10,0)])]:
            assert run(rewrite,raw)==(65,b"")
            assert run(seed,raw)==(65,b"")
        print("AFFINE_HOLDOUT",len(good),"changed programs",len(unchanged)+2,"exact fallbacks PASS",flush=True)
        for op in "+-^":
            data=ir(source(op,0x123456789abcdef));new,a,b=transformed(data)
            write(base,a);write(fast,b)
            x=MAX;i=0;n=1000000;payload=pack(x,i,n)
            want=oracle(op,x,i,n,0x123456789abcdef)
            samples={"base":[],"affine":[]};paths={"base":base,"affine":fast}
            for _ in range(31):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                    assert actual==want;samples[k].append(elapsed)
            print("AFFINE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
                "cc":os.environ.get("CC","unknown"),"cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                "op":op,"iterations":n,"bytes":{"base":len(a),"affine":len(b)},
                "runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_LOOP_OPTIMIZER NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

"""Conservative constant propagation and shift folding, independent native oracle."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1229)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(src):
            raw=src if isinstance(src,bytes) else src.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0,(st,raw[:100])
            st,data=run(parse,tokens);assert st==0,(st,raw[:100])
            return data
        def build(e,data,out):
            st,elf=run(e,data);assert st==0 and elf[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        emit={}
        for name in ("fold","propagate"):
            src=ROOT/("emit_bootstrap_"+name+".stc");out=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,src,out],check=True,timeout=65)
            emit[name]=out
        src=ROOT/"emit_bootstrap_propagate.stc";cseed=t/"cseed";s2=t/"s2";s3=t/"s3"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes())
        a=build(emit["propagate"],own,s2);b=build(s2,own,s3)
        assert a==b and run(cseed,own)==(0,a)
        print("PROPAGATE_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in emit}
        def binaries(data):
            a=build(emit["fold"],data,paths["fold"])
            b=build(s3,data,paths["propagate"])
            for e in (emit["propagate"],cseed,s2):assert run(e,data)==(0,b)
            return a,b
        def check(data,inputs,want):
            a,b=binaries(data)
            for p in paths.values():assert run(p,pack(*inputs))==want,(p,inputs,want)
            return a,b
        # Constant shifts at every count, including high-bit/wrapping limits.
        vals=[0,1,3,127,128,(1<<31)-1,1<<31,1<<63,MAX-1,MAX]
        cases=0
        for op in (25,26):
            for x in vals:
                for k in range(64):
                    result=((x<<k)&MAX) if op==25 else x>>k
                    tail=[(9,0),(1,0),(10,0)]
                    a,b=check(framed([],[],[(1,x),(op,k)]+tail),[],(0,pack(result)))
                    assert run(emit["fold"],framed([],[],[(1,result)]+tail))==(0,b)
                    cases+=1
        print("PROPAGATE_SHIFT",cases,"paired native cases PASS",flush=True)
        good=[
            ("let x=7\nlet y=x*3\nwrite64 x+y\nexit 0\n",[],(0,pack(28))),
            ("let x=7\nset x=9\nwrite64 x*3\nset x=input64\nwrite64 x\nexit 0\n",[MAX],(0,pack(27,MAX))),
            ("let x=7\nlet y=x*3\nset x=9\nwrite64 y+x\nexit 0\n",[],(0,pack(30))),
            ("let x=input64\nlet y=7\nset x=17\nset y=x+3\nwrite64 x*y\nexit 0\n",[MAX],(0,pack(340))),
            ("let x=7\nlet y=0\nwhile y<5\nset x=x+1\nset y=y+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(12))),
            ("let x=7\nif input64<1\nset x=9\nend\nwrite64 x\nexit 0\n",[1],(0,pack(7))),
            ("let x=7\nif input64<1\nset x=9\nend\nwrite64 x\nexit 0\n",[0],(0,pack(9))),
            ("let x=7\nlet y=0\nwhile y<3\nwrite64 x*3\nset y=y+1\nend\nexit 0\n",[],(0,pack(21,21,21))),
            ("let x=7\nlet y=x\nwhile y<9\nset y=y+1\nend\nwrite64 x+y\nexit 0\n",[],(0,pack(16))),
            ("fn f(a)\nlet x=7\nlet y=a+x\nreturn y+x\nend\nlet x=9\nwrite64 f(x)+x\nexit 0\n",[],(0,pack(32))),
            ("fn f(a)\nlet x=a\nreturn x+1\nend\nlet x=7\nwrite64 f(x)+f(9)\nexit 0\n",[],(0,pack(18))),
            ("let x=0\nlet y=7\nwrite64 y\nwrite64 17%x\nexit 0\n",[],(75,pack(7))),
            ("let x=7\nwrite64 x\nset x=input64\nexit 0\n",[],(74,pack(7))),
            ("array a[1]\nlet x=7\nwrite64 a[1]*x\nexit 0\n",[],(76,b"")),
            ("let x=18446744073709551615\nlet y=shr64(x,63)\nwrite64 shl64(y,63)\nexit 0\n",[],(0,pack(1<<63))),
            ("let x=5\nlet i=0\nwhile i<3\nif i==1\nset x=7\nend\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(7))),
        ]
        for src,inputs,want in good:check(ir(src),inputs,want)
        src="let a=7\nlet b=9\nwrite64 (a+b)*(a+b)\nexit 0\n"
        a,b=check(ir(src),[],(0,pack(256)));assert len(b)<len(a)
        # Random sequential stores and runtime input interspersed with known facts.
        for _ in range(90):
            state=[rng.getrandbits(64) for _ in range(4)]
            lines=[f"let v{i}={v}" for i,v in enumerate(state)]
            inputs=[];outputs=[]
            for _ in range(24):
                k=rng.randrange(4);j=rng.randrange(4);q=rng.getrandbits(64)
                if rng.randrange(5)==0:
                    lines.append(f"set v{k}=input64");inputs.append(q);state[k]=q
                elif rng.randrange(4)==0:
                    lines.append(f"write64 v{k}");outputs.append(state[k])
                else:
                    lines.append(f"set v{k}=v{j}+{q}");state[k]=(state[j]+q)&MAX
            lines+=["write64 v0+v1+v2+v3","exit 0"]
            outputs.append(sum(state)&MAX)
            check(ir("\n".join(lines)+"\n"),inputs,(0,pack(*outputs)))
        # Loop/branch facts: a variable assigned on any path is not treated as invariant.
        for _ in range(80):
            a=rng.getrandbits(64);b=rng.getrandbits(64);n=rng.randrange(25)
            src=f"let x={a}\nlet c={b}\nlet n=input64\nlet i=0\nwhile i<n\nif i%2==0\nset x=x+c\nelse\nset x=x^c\nend\nset i=i+1\nend\nwrite64 x+c\nexit 0\n"
            for i in range(n):a=((a+b)&MAX) if i%2==0 else a^b
            check(ir(src),[n],(0,pack((a+b)&MAX)))
        # Unreachable store must still conservatively invalidate mutation facts.
        raw=framed([],[],[(1,7),(7,0),(16,5),(1,9),(8,0),(6,0),(9,0),(1,0),(10,0)])
        a,b=check(raw,[],(0,pack(7)));assert a==b
        bad=[
            framed([],[],[(6,0),(9,0),(1,0),(10,0)]),
            framed([],[],[(1,0),(7,0),(16,0),(1,0),(10,0)]),
            framed([],[],[(1,0),(7,0),(1,1),(8,MAX),(1,0),(10,0)]),
            framed([],[],[(1,0),(25,64),(10,0)]),
            framed([],[(1,[(1,0),(8,0),(1,0),(18,0)])],[(1,0),(10,0)]),
            framed([],[],[(1,0),(7,1),(1,0),(10,0)]),
        ]
        for raw in bad:
            for e in [*emit.values(),s2,s3,cseed]:assert run(e,raw)==(65,b"")
        for raw in [b"",pack(0,0,0,2,1,0)]:
            for e in [*emit.values(),s2,s3,cseed]:assert run(e,raw)==(74,b"")
        print("PROPAGATE_HOLDOUT",len(good)+172,"paired program cases",len(bad)+2,"rejects PASS",flush=True)
        x=0xfedcba9876543210;n=100000
        src="let x=input64\nlet a=17\nlet b=a*19+31\nlet c=127*13\nlet n=input64\nlet i=0\nwhile i<n\nset x=x+(b^c)\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        a,b=binaries(ir(src));want=(0,pack((x+n*((17*19+31)^(127*13)))&MAX))
        times={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns();actual=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                assert actual==want;times[k].append(elapsed)
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        print("PROPAGATE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
            "cc":os.environ.get("CC","unknown"),"cpu":cpu,"iterations":n,
            "bytes":{"fold":len(a),"propagate":len(b)},"runtime":{k:stats(v) for k,v in times.items()},
            "frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_CFG_CONSTANT_PROPAGATION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

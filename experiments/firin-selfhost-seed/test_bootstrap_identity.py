"""Exact no-op elimination: emitted bytes, input/error preservation, native bootstrap."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent

def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1230)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(s):
            raw=s if isinstance(s,bytes) else s.encode()
            st,tokens=run(lex,pack(len(raw),*raw));assert st==0
            st,code=run(parse,tokens);assert st==0,(st,raw[:100])
            return code
        def build(e,data,out):
            st,elf=run(e,data);assert st==0 and elf[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
            out.write_bytes(elf);out.chmod(0o700)
            return elf
        emit={}
        for name in ("strength","identity"):
            out=t/(name+"_seed")
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/("emit_bootstrap_"+name+".stc"),out],check=True,timeout=65)
            emit[name]=out
        src=ROOT/"emit_bootstrap_identity.stc";cseed=t/"cseed";s2=t/"s2";s3=t/"s3"
        subprocess.run([cc,src,"-o",cseed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes());a=build(emit["identity"],own,s2);b=build(s2,own,s3)
        assert a==b and run(cseed,own)==(0,a)
        print("IDENTITY_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in emit}
        def binaries(data):
            a=build(emit["strength"],data,paths["strength"])
            b=build(s3,data,paths["identity"])
            for e in (emit["identity"],cseed,s2):assert run(e,data)==(0,b)
            assert len(b)<=len(a)
            return a,b
        identities=[[(1,0),(2,0)],[(1,0),(3,0)],[(1,0),(5,0)],[(1,1),(4,0)],[(25,0)],[(26,0)]]
        tail=[(9,0),(1,0),(10,0)]
        canonical=run(emit["strength"],framed([],[],[(11,0)]+tail))
        cases=0
        for ops in identities:
            a,b=binaries(framed([],[],[(11,0)]+ops+tail))
            assert len(a)-len(b)==8 and (0,b)==canonical
            for x in [0,1,MAX,1<<63]+[rng.getrandbits(64) for _ in range(30)]:
                for p in paths.values():assert run(p,pack(x))==(0,pack(x))
                cases+=1
            for p in paths.values():assert run(p,b"")== (74,b"")
        for _ in range(60):
            ops=sum((rng.choice(identities) for _ in range(rng.randrange(1,100))),[])
            a,b=binaries(framed([],[],[(11,0)]+ops+tail))
            assert (0,b)==canonical
            x=rng.getrandbits(64)
            for p in paths.values():assert run(p,pack(x))==(0,pack(x))
            cases+=1
        print("IDENTITY_BOUNDARY",cases,"paired cases PASS",flush=True)
        good=[
            ("write64 7\nwrite64 input64+0\nexit 0\n",[],(74,pack(7))),
            ("write64 7\nwrite64 (input64%0)*1\nexit 0\n",[MAX],(75,pack(7))),
            ("array a[1]\nwrite64 a[1]^0\nexit 0\n",[],(76,b"")),
            ("write64 0-input64\nexit 0\n",[7],(0,pack(MAX-6))),
            ("write64 input64*0\nexit 0\n",[MAX],(0,pack(0))),
            ("write64 input64%1\nexit 0\n",[MAX],(0,pack(0))),
            ("fn f(a)\nreturn a*1+0\nend\nwrite64 f(input64)-0\nexit 0\n",[MAX],(0,pack(MAX))),
            ("let x=input64\nlet i=0\nwhile i<9\nset x=(x^0)*1+1\nset i=i+1\nend\nwrite64 x\nexit 0\n",[MAX],(0,pack(8))),
            ("let x=input64\nif x<1\nset x=x+0\nelse\nset x=x-0\nend\nwrite64 x\nexit 0\n",[0],(0,pack(0))),
            ("write64 shl64(shr64(input64,0),0)\nexit 0\n",[MAX],(0,pack(MAX))),
        ]
        for s,inputs,want in good:
            binaries(ir(s))
            for p in paths.values():assert run(p,pack(*inputs))==want
        bad=[
            framed([],[],[(1,0),(2,0),(10,0)]),
            framed([],[],[(1,7),(1,0),(2,1),(10,0)]),
            framed([],[],[(16,2),(1,7),(1,0),(2,0),(10,0)]),
            framed([],[],[(25,0),(10,0)]),
            framed([],[(0,[(1,7),(25,0),(18,0)])],[(1,0),(10,0)]),
        ]
        for raw in bad:
            for e in [*emit.values(),s2,s3,cseed]:assert run(e,raw)==(65,b"")
        print("IDENTITY_HOLDOUT",len(good),"programs",len(bad),"rejects PASS",flush=True)
        x=0xfedcba9876543210;n=100000
        src="let x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x=shl64(shr64((x+0)*1^0,0),0)+17\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        a,b=binaries(ir(src));want=(0,pack((x+17*n)&MAX))
        samples={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns();actual=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                assert actual==want;samples[k].append(elapsed)
        print("IDENTITY_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
            "cc":os.environ.get("CC","unknown"),"cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
            "iterations":n,"bytes":{"strength":len(a),"identity":len(b)},"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_DCE NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

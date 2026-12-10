"""Native LEA selection and multiply-add/sub fusion, wrapping u64 oracle."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xB1239)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module"
        def ir(s):
            raw=s if isinstance(s,bytes) else s.encode()
            st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,raw[:120]);return data
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF",(e,st)
            assert struct.unpack_from("<QQ",b,96)==(len(b),len(b));return b
        def put(p,b):
            p.write_bytes(b);p.chmod(0o700)
        engines={}
        for name in ("strength","lea"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/("emit_bootstrap_"+name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        old=engines["strength"];lea=engines["lea"];seed=t/"seed";src=ROOT/"emit_bootstrap_lea.stc"
        subprocess.run([cc,src,"-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        own=ir(src.read_bytes());s2=t/"s2";s3=t/"s3";a=elf(lea,own);put(s2,a);put(s3,elf(s2,own))
        assert a==s3.read_bytes()==elf(seed,own)
        print("LEA_BOOTSTRAP",len(a),hashlib.sha256(a).hexdigest(),"byte-identical PASS",flush=True)
        paths={k:t/("native_"+k) for k in engines}
        def build(data):
            a,b=elf(old,data),elf(s3,data)
            for e in (lea,seed,s2):assert elf(e,data)==b
            assert len(b)<=len(a)
            for p,blob in zip(paths.values(),(a,b)):put(p,blob)
            return a,b
        tail=[(9,0),(1,0),(10,0)]
        cases=0
        vals=[0,1,MAX,1<<63,(1<<63)-1]
        scales={3:64,5:128,9:192}
        for c in (0,1,2,3,4,5,7,8,9,16,127,128,MAX,1<<63):
            raw=framed([],[],[(11,0),(1,c),(4,0)]+tail);a,b=build(raw)
            assert len(a)==len(b)
            if c in scales:assert bytes([0x58,0x48,0x8d,0x04,scales[c],0x50,0x90,0x90]) in b
            else:assert a==b
            for x in vals+[rng.getrandbits(64) for _ in range(5)]:
                for p in paths.values():assert run(p,pack(x))==(0,pack((x*c)&MAX))
                cases+=1
        for c in (2,3,5,9,11,MAX):
            for op in (2,3):
                for d in list(range(-130,131))+[-(1<<31),(1<<31)-1,1<<31,1<<63]:
                    q=d&MAX;raw=framed([],[],[(11,0),(1,c),(4,0),(1,q),(op,0)]+tail)
                    a,b=build(raw);disp=d if op==2 else -d
                    fused=c in scales and -128<=disp<=127
                    assert len(a)-len(b)==(8 if fused else 0),(c,op,d)
                    if fused:assert bytes([0x58,0x48,0x8d,0x44,scales[c],disp&255,0x50,0x90]) in b
                    for x in vals+[rng.getrandbits(64)]:
                        want=0,pack((x*c+(q if op==2 else -q))&MAX)
                        for p in paths.values():assert run(p,pack(x))==want,(c,op,d,x)
                        cases+=1
        print("LEA_BOUNDARY",cases,"paired native cases PASS",flush=True)
        good=[
            ("write64 input64*3+17\nexit 0\n",[MAX],(0,pack(14))),
            ("write64 input64*5-128\nexit 0\n",[MAX],(0,pack((MAX*5-128)&MAX))),
            ("write64 (input64*9+127)*3-7\nexit 0\n",[MAX],(0,pack(347))),
            ("write64 7\nwrite64 input64*3+17\nexit 0\n",[],(74,pack(7))),
            ("write64 7\nwrite64 (input64%0)*3+17\nexit 0\n",[1],(75,pack(7))),
            ("array a[4]\nwrite64 a[4]*3+17\nexit 0\n",[],(76,b"")),
            ("fn f(x)\nreturn x*3+17\nend\nwrite64 f(input64)*5+1\nexit 0\n",[MAX],(0,pack(71))),
            ("let x=input64\nif x<3\nset x=x*3+17\nelse\nset x=x*5-1\nend\nwrite64 x\nexit 0\n",[1],(0,pack(20))),
            ("let x=input64\nif x<3\nset x=x*3+17\nelse\nset x=x*5-1\nend\nwrite64 x\nexit 0\n",[3],(0,pack(14))),
        ]
        for src,v,w in good:
            build(ir(src))
            for p in paths.values():assert run(p,pack(*v))==w,(src,w)
        for _ in range(90):
            x=rng.getrandbits(64);lines=["let x=input64"];y=x
            for _ in range(10):
                c=rng.choice((3,5,9,11));d=rng.randrange(130)
                op=rng.choice("+-");lines.append(f"set x=x*{c}{op}{d}")
                y=(y*c+(d if op=="+" else -d))&MAX
            lines+=["write64 x","exit 0"]
            build(ir("\n".join(lines)+"\n"))
            for p in paths.values():assert run(p,pack(x))==(0,pack(y))
        bad=[
            framed([],[],[(1,3),(4,0),(10,0)]),
            framed([],[],[(11,0),(1,3),(4,1),(10,0)]),
            framed([],[],[(11,0),(1,3),(4,0),(1,7),(2,1),(10,0)]),
            framed([],[],[(16,2),(11,0),(1,3),(4,0),(1,7),(2,0),(10,0)]),
        ]
        for data in bad:
            for e in (old,lea,seed,s2,s3):assert run(e,data)==(65,b"")
        print("LEA_HOLDOUT",len(good)+90,"programs",len(bad),"rejects PASS",flush=True)
        for c in (3,5,9):
            for fused in (False,True):
                bias=17 if fused else 0
                expr=f"x*{c}+{bias}" if fused else f"x*{c}"
                src=f"let x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset x={expr}\nset i=i+1\nend\nwrite64 x\nexit 0\n"
                a,b=build(ir(src));x=MAX;n=100000;y=x
                for _ in range(n):y=(y*c+bias)&MAX
                want=0,pack(y);samples={k:[] for k in paths}
                for _ in range(31):
                    order=list(paths);rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();actual=run(paths[k],pack(x,n));elapsed=time.perf_counter_ns()-start
                        assert actual==want;samples[k].append(elapsed)
                print("LEA_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
                    "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
                    "factor":c,"fused":fused,"iterations":n,"bytes":dict(zip(paths,map(len,(a,b)))),"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_INSTRUCTION_SELECTION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

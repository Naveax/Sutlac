"""Dead array stores: preserve allocation, effects, OOB and control flow."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xA2236)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";verify=bundle/"emit_bootstrap_module"
        built={}
        for name in ("emit_bootstrap_array_direct","rewrite_array_forward","rewrite_array_dead_store"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            built[name]=out
        direct=built["emit_bootstrap_array_direct"];forward=built["rewrite_array_forward"];dse=built["rewrite_array_dead_store"]
        seed=t/"seed"
        subprocess.run([cc,ROOT/"rewrite_array_dead_store.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,s[:120]);return data
        def rewrite(e,data):
            st,new=run(e,data);assert st==0
            if e==dse:assert run(seed,data)==(0,new)
            return new
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF";return b
        paths={k:t/("native_"+k) for k in ("direct","dse","forward_dse")}
        def build(data):
            elf(verify,data)
            d=rewrite(dse,data);f=rewrite(forward,data);elf(verify,f)
            fd=rewrite(dse,f)
            for v in (d,fd):elf(verify,v);assert rewrite(dse,v)==v
            elfs=[elf(direct,v) for v in (data,d,fd)]
            for p,b in zip(paths.values(),elfs):p.write_bytes(b);p.chmod(0o700)
            return d,f,fd,elfs
        def check(data,values,want):
            result=build(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return result
        cases=0
        for length in (1,2,7,8192):
            sizes=[length]*16
            for arr in (0,7,15):
                for i in sorted(set((0,length//2,length-1))):
                    for v in (0,1,MAX,rng.getrandbits(64)):
                        # No read: store is dead. Allocation retained.
                        raw=framed(sizes,[],[(1,i),(1,v),(23,arr),(1,0),(10,0)])
                        want=framed(sizes,[],[(1,0),(10,0)])
                        d,f,fd,elfs=check(raw,[],(0,b""))
                        assert d==fd==want and len(elfs[1])<len(elfs[0])
                        # First store overwritten; second value remains visible.
                        raw=framed(sizes,[],[(1,i),(1,v),(23,arr),(1,i),(1,17),(23,arr),
                                            (1,i),(22,arr),(9,0),(1,0),(10,0)])
                        want=framed(sizes,[],[(1,i),(1,17),(23,arr),(1,i),(22,arr),(9,0),(1,0),(10,0)])
                        d,f,fd,elfs=check(raw,[],(0,pack(17)));assert d==want
                        # Forward then remove all pure stores in a now unread array.
                        assert fd==framed(sizes,[],[(1,17),(9,0),(1,0),(10,0)])
                        cases+=2
                    for bad in (length,MAX):
                        raw=framed(sizes,[],[(1,bad),(1,7),(23,arr),(1,0),(10,0)])
                        d,f,fd,elfs=check(raw,[],(76,b""));assert d==fd==raw
                        cases+=1
        print("ARRAY_DSE_BOUNDARY",cases,"three-way cases PASS",flush=True)
        good=[
            ("array a[4]\nlet x=input64\nset a[3]=x\nwrite64 x\nexit 0\n",[MAX],(0,pack(MAX)),True),
            ("array a[4]\nset a[3]=input64\nexit 0\n",[],(74,b""),False),
            ("array a[4]\nset a[3]=input64\nexit 0\n",[7],(0,b""),False),
            ("array a[4]\nset a[3]=1%0\nexit 0\n",[],(75,b""),False),
            ("array a[4]\nset a[4]=7\nexit 0\n",[],(76,b""),False),
            ("array a[4]\nset a[input64]=7\nexit 0\n",[4],(76,b""),False),
            ("array a[4]\narray b[4]\nset a[3]=7\nset b[3]=9\nwrite64 b[3]\nexit 0\n",[],(0,pack(9)),True),
            ("array a[4]\nset a[3]=7\nwrite64 a[3]\nset a[3]=9\nwrite64 a[3]\nexit 0\n",[],(0,pack(7,9)),False),
            ("array a[4]\nlet i=0\nwhile i<9\nset a[3]=i\nset i=i+1\nend\nwrite64 i\nexit 0\n",[],(0,pack(9)),True),
            ("array a[4]\nlet i=0\nwhile i<9\nset a[3]=i\nset i=i+1\nend\nwrite64 a[3]\nexit 0\n",[],(0,pack(8)),False),
            ("array a[4]\nif input64==1\nset a[3]=7\nend\nwrite64 9\nexit 0\n",[1],(0,pack(9)),True),
            ("array a[4]\nif input64==1\nset a[3]=7\nend\nwrite64 a[3]\nexit 0\n",[0],(0,pack(0)),False),
            ("fn f(x)\nreturn x%0\nend\narray a[4]\nset a[3]=f(7)\nexit 0\n",[],(75,b""),False),
        ]
        for src,values,want,changed in good:
            raw=ir(src);d,f,fd,_=check(raw,values,want);assert (d!=raw)==changed,(src,changed)
        # A branch to an eliminated statement must land at its successor.
        raw=framed([4],[],[(16,1),(1,3),(1,7),(23,0),(1,9),(9,0),(1,0),(10,0)])
        d,f,fd,_=check(raw,[],(0,pack(9)))
        assert d==framed([4],[],[(16,1),(1,9),(9,0),(1,0),(10,0)])
        # Unreachable read is still conservatively counted.
        raw=framed([4],[],[(1,3),(1,7),(23,0),(16,7),(1,3),(22,0),(9,0),(1,0),(10,0)])
        d,f,fd,_=check(raw,[],(0,b""));assert d==raw
        # Regression: deleting an unread-array store can expose another
        # overwrite. A reverse pass must settle the full chain at once.
        for count in (3,4,17,64,1024):
            ops=[]
            for j in range(count):
                ops.extend([(1,0),(1,j),(23,0),(1,0),(1,j),(23,1)])
            ops.extend([(1,0),(22,0),(9,0),(1,0),(10,0)])
            raw=framed([1,1],[],ops)
            d,f,fd,_=check(raw,[],(0,pack(count-1)))
            assert d==framed([1,1],[],[(1,0),(1,count-1),(23,0),
                                      (1,0),(22,0),(9,0),(1,0),(10,0)])
        print("ARRAY_DSE_FIXED_POINT",5,"chain regression cases PASS",flush=True)
        for _ in range(100):
            state=[[0]*8,[0]*9];lines=["array a[8]","array b[9]"];output=[]
            for j in range(20):
                ai=rng.randrange(2);k=rng.randrange(len(state[ai]));v=rng.getrandbits(64);name="ab"[ai]
                lines.append(f"set {name}[{k}]={v}");state[ai][k]=v
                if j%3==0:
                    v=rng.getrandbits(64);lines.append(f"set {name}[{k}]={v}");state[ai][k]=v
                if rng.randrange(2):
                    k=rng.randrange(8);lines.append(f"write64 a[{k}]");output.append(state[0][k])
            lines.append("exit 0")
            check(ir("\n".join(lines)+"\n"),[],(0,pack(*output)))
        print("ARRAY_DSE_HOLDOUT",len(good)+102,"program cases PASS",flush=True)
        src="array a[4]\nlet x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset a[3]=x\nset x=a[3]+17\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        d,f,fd,elfs=build(ir(src));assert fd!=f
        x=MAX;n=100000;payload=pack(x,n);want=0,pack((x+17*n)&MAX)
        samples={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                assert actual==want;samples[k].append(elapsed)
        print("ARRAY_DSE_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
            "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
            "iterations":n,"bytes":dict(zip(paths,map(len,elfs))),"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MEMORY_SSA NOT_RUN; ALLOCATION_ELIMINATION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

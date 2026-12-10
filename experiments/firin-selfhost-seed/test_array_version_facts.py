"""Versioned local-value forwarding and composition with verified loop elimination."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xA2238)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";verify=bundle/"emit_bootstrap_module"
        engines={}
        for name in ("rewrite_array_block_facts","rewrite_array_version_facts","rewrite_array_dead_store","rewrite_affine_series","emit_bootstrap_array_direct"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        old=engines["rewrite_array_block_facts"];facts=engines["rewrite_array_version_facts"];dse=engines["rewrite_array_dead_store"];series=engines["rewrite_affine_series"];emit=engines["emit_bootstrap_array_direct"]
        seed=t/"seed"
        subprocess.run([cc,ROOT/"rewrite_array_version_facts.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
        def ir(s):
            raw=s.encode();st,tok=run(lex,pack(len(raw),*raw));assert st==0
            st,data=run(parse,tok);assert st==0,(st,s[:120]);return data
        def elf(e,data):
            st,b=run(e,data);assert st==0 and b[:4]==b"\x7fELF",(e,st);return b
        def rewrite(e,data):
            st,new=run(e,data);assert st==0
            if e==facts:assert run(seed,data)==(0,new)
            elf(verify,new)
            return new
        paths={k:t/("native_"+k) for k in ("base","version","version_dse","version_dse_series")}
        def build(data):
            elf(verify,data)
            f=rewrite(facts,data);d=rewrite(dse,f);g=rewrite(series,d)
            elfs=[elf(emit,v) for v in (data,f,d,g)]
            for p,b in zip(paths.values(),elfs):p.write_bytes(b);p.chmod(0o700)
            return f,d,g,elfs
        def check(data,values,want):
            result=build(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return result
        good=[
            ("array a[8]\nlet x=input64\nlet y=0\nset a[7]=x\nset y=17\nwrite64 y\nwrite64 a[7]\nexit 0\n",[MAX],(0,pack(17,MAX)),True),
            ("array a[8]\nlet x=input64\nset a[7]=x\nset x=17\nwrite64 a[7]\nexit 0\n",[MAX],(0,pack(MAX)),False),
            ("array a[8]\nlet x=input64\nset a[7]=x\nwrite64 a[7]\nset x=17\nwrite64 a[7]\nexit 0\n",[MAX],(0,pack(MAX,MAX)),True),
            ("array a[8]\nlet x=input64\nset a[7]=x\nset x=17\nset a[7]=x\nwrite64 a[7]\nexit 0\n",[MAX],(0,pack(17)),True),
            ("array a[8]\nlet x=input64\nset a[7]=x\nset x=input64\nwrite64 a[7]\nexit 0\n",[7],(74,b""),False),
            ("array a[8]\nlet x=input64\nset a[7]=x\nset a[input64]=19\nwrite64 a[7]\nexit 0\n",[7,7],(0,pack(19)),False),
            ("array a[8]\nlet x=input64\nset a[7]=x\nif input64==1\nset x=19\nend\nwrite64 a[7]\nexit 0\n",[7,1],(0,pack(7)),False),
            ("array a[8]\nlet x=input64\nlet i=0\nset a[7]=x\nwhile i<3\nwrite64 a[7]\nset x=19\nset i=i+1\nend\nexit 0\n",[7],(0,pack(7,7,7)),False),
            ("array a[8]\nlet x=input64\nlet i=0\nwhile i<3\nset a[7]=x\nwrite64 i\nwrite64 a[7]\nset x=x+1\nset i=i+1\nend\nexit 0\n",[7],(0,pack(0,7,1,8,2,9)),True),
            ("array a[8]\nlet x=input64\nset a[8]=x\nwrite64 a[8]\nexit 0\n",[7],(76,b""),False),
            ("fn f(x)\nreturn x+1\nend\narray a[8]\nlet x=input64\nset a[7]=x\nwrite64 f(x)\nwrite64 a[7]\nexit 0\n",[7],(0,pack(8,7)),True),
            ("array a[8192]\nlet x=input64\nlet y=input64\nset a[0]=x\nset a[4096]=y\nwrite64 a[0]\nwrite64 a[4096]\nexit 0\n",[7,9],(0,pack(7,9)),True),
            ("array a[8]\nlet x=input64\nlet y=input64\nset a[0]=x\nset a[1]=y\nset x=0\nwrite64 a[0]\nwrite64 a[1]\nexit 0\n",[7,9],(0,pack(7,9)),True),
        ]
        for src,values,want,changed in good:
            raw=ir(src);f,d,g,_=check(raw,values,want);assert (f!=raw)==changed,(src,changed)
        # Exact IR and branch-entry protection.
        raw=framed([8],[],[(11,0),(7,0),(1,7),(6,0),(23,0),(1,17),(9,0),(1,7),(22,0),(9,0),(1,0),(10,0)])
        f,d,g,_=check(raw,[MAX],(0,pack(17,MAX)))
        assert rewrite(old,raw)==raw
        assert f==framed([8],[],[(11,0),(7,0),(1,7),(6,0),(23,0),(1,17),(9,0),(6,0),(9,0),(1,0),(10,0)])
        assert d==framed([8],[],[(11,0),(7,0),(1,17),(9,0),(6,0),(9,0),(1,0),(10,0)])
        raw=framed([8],[],[(11,0),(7,0),(16,6),(1,7),(6,0),(23,0),(1,7),(22,0),(9,0),(1,0),(10,0)])
        f,d,g,_=check(raw,[MAX],(0,pack(0)));assert f==raw
        for _ in range(160):
            vals=[rng.getrandbits(64) for _ in range(4)]
            a=[0]*8;b=[0]*9;inputs=vals[:];out=[]
            lines=["array a[8]","array b[9]"]+[f"let v{i}=input64" for i in range(4)]
            for j in range(32):
                arr,name=(a,"a") if rng.randrange(2)==0 else (b,"b")
                k=rng.randrange(len(arr));v=rng.randrange(4);mode=rng.randrange(6);q=rng.getrandbits(64)
                if mode==0:
                    lines.append(f"set v{v}=input64");inputs.append(q);vals[v]=q
                elif mode==1:
                    lines.append(f"set {name}[{k}]=v{v}");arr[k]=vals[v]
                elif mode==2:
                    lines.append(f"set {name}[{k}]={q}");arr[k]=q
                elif mode==3:
                    lines.append(f"set {name}[input64]=v{v}");inputs.append(k);arr[k]=vals[v]
                elif mode==4:
                    lines.append(f"set v{v}=v{v}+1");vals[v]=(vals[v]+1)&MAX
                else:
                    lines.append(f"write64 {name}[{k}]");out.append(arr[k])
                if j%5==0:
                    lines.append(f"write64 {name}[{k}]");out.append(arr[k])
            lines.append("exit 0")
            check(ir("\n".join(lines)+"\n"),inputs,(0,pack(*out)))
        print("ARRAY_VERSION_HOLDOUT",len(good)+162,"four-way programs PASS",flush=True)
        src="array a[8]\nlet x=input64\nlet i=input64\nlet n=input64\nlet c=input64\nwhile i<n\nset a[7]=c\nset x=x+a[7]\nset i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0\n"
        raw=ir(src);f,d,g,elfs=build(raw)
        assert raw!=f and f!=d and d!=g
        assert rewrite(old,raw)==raw
        # Verify all stages preserve the array allocation header.
        assert all(v[:16]==raw[:16] for v in (f,d,g))
        cases=huge=0
        for c in (0,1,3,1<<63,MAX,*[rng.getrandbits(64) for _ in range(35)]):
            for i,n in ((0,0),(1,0),(0,1),(0,17),(MAX-17,MAX),(MAX,MAX),(3,31)):
                x=rng.getrandbits(64);want=0,pack((x+max(0,n-i)*c)&MAX,max(i,n))
                for p in paths.values():assert run(p,pack(x,i,n,c))==want
                cases+=1
            for i,n in ((0,MAX),(0,1<<63),(1,MAX),(MAX,0)):
                x=rng.getrandbits(64);want=0,pack((x+max(0,n-i)*c)&MAX,max(i,n))
                assert run(paths["version_dse_series"],pack(x,i,n,c))==want
                huge+=1
        for k in range(4):
            for p in paths.values():assert run(p,pack(*range(k)))==(74,b"")
        print("ARRAY_VERSION_COMPOSITION",cases,"bounded",huge,"huge closed-form cases PASS",flush=True)
        x=MAX;i=0;n=1000000;c=17;payload=pack(x,i,n,c);want=0,pack((x+n*c)&MAX,n)
        samples={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                assert actual==want;samples[k].append(elapsed)
        print("ARRAY_VERSION_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
            "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
            "iterations":n,"bytes":dict(zip(paths,map(len,elfs))),"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MEMORY_SSA NOT_RUN; ALLOCATION_ELIMINATION NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

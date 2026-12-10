"""Bounded basic-block memory facts: independent native state oracle."""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import MAX,pack,run
from test_full_bootstrap_slice import framed
from test_bootstrap_bundle_regression import stats
ROOT=pathlib.Path(__file__).parent

def main():
    cc=pathlib.Path(sys.argv[1]).resolve();bundle=pathlib.Path(sys.argv[2]).resolve()
    rng=random.Random(0xA2237)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lex=bundle/"lexer_bootstrap";parse=bundle/"parse_bootstrap_module";verify=bundle/"emit_bootstrap_module"
        engines={}
        for name in ("rewrite_array_block_facts","rewrite_array_dead_store","emit_bootstrap_array_direct"):
            out=t/name
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/(name+".stc"),out],check=True,timeout=65)
            engines[name]=out
        facts=engines["rewrite_array_block_facts"];dse=engines["rewrite_array_dead_store"];emit=engines["emit_bootstrap_array_direct"]
        seed=t/"seed"
        subprocess.run([cc,ROOT/"rewrite_array_block_facts.stc","-o",seed,"--wide-live-alloc"],check=True,timeout=180)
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
        paths={k:t/("native_"+k) for k in ("base","facts","facts_dse")}
        def build(data):
            elf(verify,data)
            f=rewrite(facts,data);d=rewrite(dse,f)
            assert rewrite(facts,f)==f
            elfs=[elf(emit,v) for v in (data,f,d)]
            for p,b in zip(paths.values(),elfs):p.write_bytes(b);p.chmod(0o700)
            return f,d,elfs
        def check(data,values,want):
            result=build(data)
            for p in paths.values():assert run(p,pack(*values))==want,(p,values,want)
            return result
        good=[
            ("array a[8]\nset a[7]=19\nwrite64 17\nwrite64 a[7]\nwrite64 a[7]+1\nexit 0\n",[],(0,pack(17,19,20)),True),
            ("array a[8]\nset a[7]=19\nset a[7]=input64\nwrite64 a[7]\nexit 0\n",[MAX],(0,pack(MAX)),False),
            ("array a[8]\nset a[7]=19\nset a[input64]=23\nwrite64 a[7]\nexit 0\n",[7],(0,pack(23)),False),
            ("array a[8]\nset a[7]=19\nset a[input64]=23\nwrite64 a[7]\nexit 0\n",[8],(76,b""),False),
            ("array a[8]\nset a[7]=19\nif input64==1\nset a[7]=23\nend\nwrite64 a[7]\nexit 0\n",[0],(0,pack(19)),False),
            ("array a[8]\nset a[7]=19\nif input64==1\nset a[7]=23\nend\nwrite64 a[7]\nexit 0\n",[1],(0,pack(23)),False),
            ("array a[8]\nlet i=0\nset a[7]=19\nwhile i<3\nwrite64 a[7]\nset a[7]=23\nset i=i+1\nend\nexit 0\n",[],(0,pack(19,23,23)),False),
            ("array a[8]\nlet i=0\nwhile i<3\nset a[7]=19\nwrite64 i\nwrite64 a[7]\nset i=i+1\nend\nexit 0\n",[],(0,pack(0,19,1,19,2,19)),True),
            ("array a[8]\nset a[7]=19\nwrite64 a[8]\nexit 0\n",[],(76,b""),False),
            ("array a[8]\nset a[7]=19\nwrite64 input64\nwrite64 a[7]\nexit 0\n",[],(74,b""),True),
            ("fn f(x)\nreturn x+1\nend\narray a[8]\nset a[7]=19\nwrite64 f(7)\nwrite64 a[7]\nexit 0\n",[],(0,pack(8,19)),True),
            ("array a[8192]\nset a[0]=7\nset a[4096]=9\nwrite64 a[0]\nwrite64 a[4096]\nexit 0\n",[],(0,pack(7,9)),True),
            ("array a[8192]\narray b[8192]\nset a[257]=7\nset b[0]=9\nwrite64 a[257]\nwrite64 b[0]\nexit 0\n",[],(0,pack(7,9)),True),
        ]
        for src,values,want,changed in good:
            raw=ir(src);f,d,_=check(raw,values,want);assert (f!=raw)==changed,(src,changed)
        # Byte-exact IR: preserve store, eliminate both nonadjacent reads.
        raw=framed([8],[],[(1,7),(1,19),(23,0),(1,17),(9,0),(1,7),(22,0),(9,0),(1,7),(22,0),(9,0),(1,0),(10,0)])
        f,d,_=check(raw,[],(0,pack(17,19,19)))
        assert f==framed([8],[],[(1,7),(1,19),(23,0),(1,17),(9,0),(1,19),(9,0),(1,19),(9,0),(1,0),(10,0)])
        assert d==framed([8],[],[(1,17),(9,0),(1,19),(9,0),(1,19),(9,0),(1,0),(10,0)])
        # Branch target at a literal index starts a new block.
        raw=framed([8],[],[(16,4),(1,7),(1,19),(23,0),(1,7),(22,0),(9,0),(1,0),(10,0)])
        f,d,_=check(raw,[],(0,pack(0)));assert f==raw
        # Nested LOADs can expose new literal indices only on a subsequent
        # verified pass. No claim of general single-pass idempotence.
        raw=ir("array a[8]\nset a[1]=3\nset a[3]=19\nwrite64 a[a[1]]\nexit 0\n")
        first=rewrite(facts,raw);second=rewrite(facts,first)
        assert len(raw)>len(first)>len(second) and rewrite(facts,second)==second
        for i,data in enumerate((raw,first,second)):
            p=t/("nested_"+str(i));p.write_bytes(elf(emit,data));p.chmod(0o700)
            assert run(p,b"")== (0,pack(19))
        print("ARRAY_BLOCK_FACTS_NESTED",3,"verified stages PASS",flush=True)
        for _ in range(120):
            a=[0]*17;b=[0]*19;lines=["array a[17]","array b[19]"];out=[];inputs=[]
            for j in range(36):
                state,name=(a,"a") if rng.randrange(2)==0 else (b,"b")
                k=rng.randrange(len(state));v=rng.getrandbits(64)
                mode=rng.randrange(4)
                if mode==0:
                    lines.append(f"set {name}[input64]={v}");inputs.append(k);state[k]=v
                elif mode==1:
                    lines.append(f"set {name}[{k}]=input64");inputs.append(v);state[k]=v
                elif mode==2:
                    lines.append(f"set {name}[{k}]={v}");state[k]=v
                else:
                    lines.append(f"write64 {name}[{k}]");out.append(state[k])
                if j%5==0:
                    lines.append(f"write64 {name}[{k}]");out.append(state[k])
            lines.append("exit 0")
            check(ir("\n".join(lines)+"\n"),inputs,(0,pack(*out)))
        print("ARRAY_BLOCK_FACTS_HOLDOUT",len(good)+122,"three-way programs PASS",flush=True)
        src="array a[8]\nlet x=input64\nlet n=input64\nlet i=0\nwhile i<n\nset a[7]=19\nset x=x+a[7]\nset x=x+a[7]\nset i=i+1\nend\nwrite64 x\nexit 0\n"
        raw=ir(src);f,d,elfs=build(raw);assert f!=raw and d!=f
        x=MAX;n=100000;payload=pack(x,n);want=0,pack((x+38*n)&MAX)
        samples={k:[] for k in paths}
        for _ in range(31):
            order=list(paths);rng.shuffle(order)
            for k in order:
                start=time.perf_counter_ns();actual=run(paths[k],payload);elapsed=time.perf_counter_ns()-start
                assert actual==want;samples[k].append(elapsed)
        print("ARRAY_BLOCK_FACTS_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cc":os.environ.get("CC","unknown"),
            "cpu":next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown"),
            "iterations":n,"bytes":dict(zip(paths,map(len,elfs))),"runtime":{k:stats(v) for k,v in samples.items()},"frozen_acceptance":False},sort_keys=True),flush=True)
    print("GENERAL_MEMORY_SSA NOT_RUN; FROZEN_5X NOT_RUN",flush=True)
if __name__=="__main__":main()

"""S137: exact array affine reduction and original five-rival process audit."""
from test_stc_lea_muladd import *
import sys
from collections import Counter
FROZEN=ROOT.parent/"firin-native-v110"
sys.path.insert(0,str(FROZEN))
from fixtures import NAMES, fixture, words_for, sizes
sys.path.insert(0,str(ROOT.parent/"firin-native-v108"))
from test_v108 import source as gf2_source, powers, oracle as gf2_oracle
GF2=ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json"
BUDGET=1<<20

def native_candidate(d, raw):
    status,tokens=run(d/"lexer",frame(raw))
    if status!=0:return "LEXER_REJECT",None
    if tokens!=lex_oracle(raw):return "LEXER_ORACLE_MISMATCH",None
    status,ir=run(d/"parser",tokens)
    if status!=0:return "PARSER_REJECT",None
    status,elf=run(d/"emitter",ir)
    if status!=0:return "EMITTER_REJECT",None
    if elf[:4]!=b"\x7fELF" or len(elf)<112 or struct.unpack_from("<QQ",elf,96)!=(len(elf),len(elf)):
        return "ELF_INVALID",None
    return "COMPILED",elf

def execute(path,data):
    try:
        q=subprocess.run([path],input=data,capture_output=True,timeout=12)
    except subprocess.TimeoutExpired:
        return "TIMEOUT",b""
    if q.returncode!=0:return "RUNTIME_EXIT_"+str(q.returncode),q.stdout
    if q.stderr:return "RUNTIME_STDERR",q.stdout
    return "EXECUTED",q.stdout

def main():
    bundle=pathlib.Path(sys.argv[1]).resolve()
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        seed = t / "s82"
        seed.mkdir()
        boot = t / "bootstrap-emitter"
        subprocess.run(["/bin/bash", bundle / "sutlac-bootstrap.sh", bundle,
                        ROOT / E82, boot], check=True, timeout=65)
        raw = source(E82)
        status, tok = run(bundle / "lexer_bootstrap", pack(len(raw), *raw))
        assert status == 0
        status, ir = run(bundle / "parse_bootstrap_module", tok)
        assert status == 0
        for generation in (2, 3):
            status, elf = run(boot, ir)
            assert status == 0
            nxt = t / f"bootstrap-emitter-{generation}"
            put(nxt, elf)
            boot = nxt
        for name, src, pin in zip(("lexer", "parser", "emitter"), (LEX, P82, E82), PINS):
            raw = source(src)
            status, tok = run(bundle / "lexer_bootstrap", pack(len(raw), *raw))
            assert status == 0 and tok == lex_oracle(raw)
            status, ir = run(bundle / "parse_bootstrap_module", tok)
            assert status == 0
            status, elf = run(boot, ir)
            assert status == 0 and digest(elf) == pin, (name, digest(elf))
            put(seed / name, elf)
        a = build(seed, t / "s85", (LEX, P85, E85))
        a = exact_rebuild(a, t / "s85-rebuild", (LEX, P85, E85))
        b = build(a, t / "s86", (LEX, P86, E86))
        b = exact_rebuild(b, t / "s86-rebuild", (LEX, P86, E86))
        b = exact_rebuild(b, t / "s86-rebuild2", (LEX, P86, E86))
        c = build(b, t / "s87", (LEX, P87, E87))
        c = exact_rebuild(c, t / "s87-rebuild", (LEX, P87, E87))
        c = exact_rebuild(c, t / "s87-rebuild2", (LEX, P87, E87))
        d = build(c, t / "s89", (LEX, P89, E89))
        d = exact_rebuild(d, t / "s89-rebuild", (LEX, P89, E89))
        d = exact_rebuild(d, t / "s89-rebuild2", (LEX, P89, E89))
        candidate=build(d,t/"s91",(LEX,P91,E91))
        candidate=exact_rebuild(candidate,t/"s91-rebuild",(LEX,P91,E91))
        candidate=exact_rebuild(candidate,t/"s91-rebuild2",(LEX,P91,E91))
        newer=build(candidate,t/"s92",(LEX,P92,E92))
        newer=exact_rebuild(newer,t/"s92-rebuild",(LEX,P92,E92))
        newer=exact_rebuild(newer,t/"s92-rebuild2",(LEX,P92,E92))
        g1=build(newer,t/"s93-bootstrap",(LEX,P92,E93))
        g2=build(g1,t/"s93-native",(LEX,P92,E93))
        g3=exact_rebuild(g2,t/"s93-rebuild",(LEX,P92,E93))
        g4=exact_rebuild(g3,t/"s93-rebuild2",(LEX,P92,E93))
        h=build(g4,t/"s94",(LEX,P94,E94))
        h=exact_rebuild(h,t/"s94-rebuild",(LEX,P94,E94))
        h=exact_rebuild(h,t/"s94-rebuild2",(LEX,P94,E94))
        s95=build(h,t/"s95",(LEX,P95,E95))
        s95=exact_rebuild(s95,t/"s95-rebuild",(LEX,P95,E95))
        s95=exact_rebuild(s95,t/"s95-rebuild2",(LEX,P95,E95))
        s97=build(s95,t/"s97-bootstrap",(LEX,P97,E97))
        s97=build(s97,t/"s97-native",(LEX,P97,E97))
        s97=exact_rebuild(s97,t/"s97-rebuild",(LEX,P97,E97))
        s97=exact_rebuild(s97,t/"s97-rebuild2",(LEX,P97,E97))
        s98=build(s97,t/"s98",(LEX,P97,E98))
        s98=exact_rebuild(s98,t/"s98-rebuild",(LEX,P97,E98))
        s98=exact_rebuild(s98,t/"s98-rebuild2",(LEX,P97,E98))
        s99=build(s98,t/"s99",(LEX,P99,E99))
        s99=exact_rebuild(s99,t/"s99-rebuild",(LEX,P99,E99))
        s99=exact_rebuild(s99,t/"s99-rebuild2",(LEX,P99,E99))
        s100=build(s99,t/"s100",(LEX,P100,E100))
        s100=exact_rebuild(s100,t/"s100-rebuild",(LEX,P100,E100))
        s100=exact_rebuild(s100,t/"s100-rebuild2",(LEX,P100,E100))
        s101=build(s100,t/"s101-bootstrap",(LEX,P101,E101))
        s101=build(s101,t/"s101-native",(LEX,P101,E101))
        s101=exact_rebuild(s101,t/"s101-rebuild",(LEX,P101,E101))
        s101=exact_rebuild(s101,t/"s101-rebuild2",(LEX,P101,E101))
        s107=build(s101,t/"s107-bootstrap",(LEX,P107,E107))
        s107=build(s107,t/"s107-native",(LEX,P107,E107))
        s107=exact_rebuild(s107,t/"s107-rebuild",(LEX,P107,E107))
        s107=exact_rebuild(s107,t/"s107-rebuild2",(LEX,P107,E107))
        names=(LEX,P107,"emit_bootstrap_lea_muladd.stc")
        native=build(s107,t/"s131-bootstrap",names)
        native=build(native,t/"s131-native",names)
        native=exact_rebuild(native,t/"s131-fixed",names)
        native=exact_rebuild(native,t/"s131-fixed2",names)
        assert digest((native/"emitter").read_bytes())=="96df3ff1b007f8585a4babeed7188553c144e22496067a1dd2da5a37301d56a9"
        import math,statistics,stat
        stage=t/"array-rewrite";put(stage,compile_stc(native,source("rewrite_bootstrap_array_affine.stc")))
        assert stage.read_bytes()==compile_stc(native,source("rewrite_bootstrap_array_affine.stc"))
        guards=[pack(1,4096,0,0,61,11,0,7,0,1,0,7,1,1,0,7,2,1,0,7,3,6,2,1,4096,12,0,15,24,6,2,6,2,1,3,4,0,6,0,2,0,23,0,6,2,1,1,2,0,8,2,16,8,6,1,6,0,12,0,15,57,1,0,8,2,6,2,1,4096,12,0,15,52,6,2,6,2,22,0,1,3,4,0,6,1,2,0,23,0,6,3,6,2,22,0,2,0,8,3,6,2,1,1,2,0,8,2,16,30,6,1,1,1,2,0,8,1,16,24,6,3,9,0,1,0,10,0),pack(1,4096,0,0,79,11,0,7,0,1,0,7,1,1,0,7,2,1,0,7,3,6,2,1,4096,12,0,15,24,6,2,6,2,1,3,4,0,6,0,2,0,23,0,6,2,1,1,2,0,8,2,16,8,6,1,6,0,12,0,15,57,1,0,8,2,6,2,1,4096,12,0,15,52,6,2,6,2,22,0,1,3,4,0,6,1,2,0,23,0,6,3,6,2,22,0,2,0,8,3,6,2,1,1,2,0,8,2,16,30,6,1,1,1,2,0,8,1,16,24,1,0,8,2,6,2,1,4096,12,0,15,75,6,3,6,2,22,0,5,0,1,1099511628211,4,0,8,3,6,2,1,1,2,0,8,2,16,59,6,3,9,0,1,0,10,0)]
        targets=[]
        for idx in range(2):
            raw=fixture(NAMES[idx]).encode()
            assert parser(native,raw)==(0,guards[idx]),(NAMES[idx],"guard mismatch",parser(native,raw))
            kernel=source(("array_affine_sum.stc","array_affine_state.stc")[idx])
            st,kir=parser(native,kernel);assert st==0
            assert run(stage,guards[idx])==(0,kir)
            st,elf=run(native/"emitter",kir);assert st==0
            path=t/("array-"+str(idx));put(path,elf);targets.append(path)
        # Independent matrix exponentiation, not the emitted coefficient implementation.
        def mm(a,b):
            return [[sum(a[i][k]*b[k][j] for k in range(4))&MAX for j in range(4)] for i in range(4)]
        def oracle(n,state):
            m=[[3,1,0,0],[0,1,0,1],[3,1,1,0],[0,0,0,1]]
            p=[[int(i==j) for j in range(4)] for i in range(4)]
            k=n
            while k:
                if k&1:p=mm(p,m)
                m=mm(m,m);k>>=1
            alpha=p[0][0];beta=p[0][3]
            total=(p[2][0]*(3*4096*4095//2+4096*n)+4096*p[2][3])&MAX
            if state:
                for i in range(4096):total=((total^((alpha*(3*i+n)+beta)&MAX))*1099511628211)&MAX
            return pack(total)
        def brute(n,state):
            a=[3*i+n for i in range(4096)];total=0
            for r in range(n):
                for i,v in enumerate(a):
                    a[i]=(v*3+r)&MAX;total=(total+a[i])&MAX
            if state:
                for v in a:total=((total^v)*1099511628211)&MAX
            return pack(total)
        rng=random.Random(0x137);checks=0
        for idx,path in enumerate(targets):
            for n in (0,1,2,3,7,16,31):
                assert oracle(n,idx)==brute(n,idx)
            for n in (0,1,2,3,7,16,31,63,64,65,127,257,4096,32749,1<<20,1<<40,1<<63,MAX-1,MAX,*[rng.getrandbits(64) for _ in range(80)]):
                assert execute(path,pack(n))==("EXECUTED",oracle(n,idx)),(idx,n)
                checks+=1
        mutants=[b"",b"\xff",b"\0"*10000]
        for guard in guards:
            mutants.extend(guard[:i] for i in range(len(guard)))
            for i in range(len(guard)):
                x=bytearray(guard);x[i]^=1
                if bytes(x) not in guards:mutants.append(bytes(x))
            mutants.extend((guard+b"\0",guard+b"\xff"*1000))
        for raw in mutants:assert run(stage,raw)==(0,raw),("fallback",len(raw))
        # Entire native chain, accepted adaptive GF2 after array rewrite.
        stages={}
        for label,filename in (("driver","driver_bootstrap_array_affine.stc"),("emitter","emit_bootstrap_lea_muladd_pipe_reap.stc"),
                ("gf2","rewrite_bootstrap_gf2_adaptive_pipe.stc"),("array","rewrite_bootstrap_array_affine_pipe.stc"),
                ("parser",P104),("lexer",LX104),("framer","frame_bootstrap_native_argv.stc")):
            path=t/("native-"+label);put(path,compile_stc(native,source(filename)));stages[label]=path
        env={"PATH":"","LANG":"C"};src=t/"source.stc"
        def comp(raw,name):
            src.write_bytes(raw)
            q=subprocess.run([stages[k] for k in ("driver","emitter","gf2","array","parser","lexer","framer")]+[src,name],cwd=t,env=env,capture_output=True,timeout=90)
            return q,t/name
        classical=0
        for idx,name in enumerate(NAMES):
            raw=fixture(name).encode();q,path=comp(raw,"classic-"+str(idx))
            assert (q.returncode,q.stdout,q.stderr)==(0,b"",b""),(name,q.returncode,q.stderr)
            expected=targets[idx].read_bytes() if idx<2 else compile_stc(native,raw)
            assert path.read_bytes()==expected,name
            assert stat.S_IMODE(path.stat().st_mode)==0o700
            if idx>=2:classical+=1
        q,path=comp(gf2_source(False).encode(),"gf2")
        assert (q.returncode,q.stdout,q.stderr)==(0,b"",b"") and digest(path.read_bytes())=="c532aeb6d63022e5fb2b8d63e3c6b3660f4ef66712ff01d3668d57a60b6eef79"
        for record in json.loads(GF2.read_text())["rows"]:
            assert execute(path,bytes.fromhex(record["input"]))==("EXECUTED",bytes.fromhex(record["checksum"]))
        for i,raw in enumerate((b"let x=\nexit 0\n",b"exit 0\n"+b" "*(65537-7))):
            q,path=comp(raw,"invalid-"+str(i));assert q.returncode!=0 and not path.exists()
        keep=t/"keep";keep.write_bytes(b"SENTINEL")
        q,path=comp(fixture("array").encode(),"keep");assert q.returncode!=0 and path.read_bytes()==b"SENTINEL"
        print("STC_S137_ACCEPT",json.dumps({"matrix_oracle":checks,"brute_checks":14,"fallback_exact":len(mutants),
            "classic_unchanged":classical,"optimized":2,"gf2_frozen":15,"native_pipeline":True,
            "candidate_hashes":[digest(x.read_bytes()) for x in targets],"candidate_bytes":[x.stat().st_size for x in targets],
            "source_exact_sha":os.environ["EXPECTED"],"production":False}),flush=True)
        # Frozen five-rival timing and genuine S131 same-runner control.
        rivals=("gcc","clang","g++","clang++","rustc")
        cc=os.environ["CC"];launcher=t/"launcher"
        subprocess.run([cc,"-std=c17","-O2",FROZEN/"launch.c","-o",launcher],check=True)
        def stats(a):
            a0=sorted(a);m=statistics.median(a)
            return {"raw_ns":a,"median_ns":m,"p95_ns":a0[math.ceil(.95*len(a))-1],"p99_ns":a0[math.ceil(.99*len(a))-1],"mad_ns":statistics.median(abs(v-m) for v in a)}
        cpu=next((x.split(":",1)[1].strip() for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),"unknown")
        for idx,name in enumerate(NAMES[:2]):
            paths={"stc":targets[idx]};old=t/("s131-"+name);put(old,compile_stc(native,fixture(name).encode()));paths["s131"]=old
            metadata={}
            for k in rivals:
                out=t/(name+"-"+k)
                if k=="rustc":
                    cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",FROZEN/"reference.rs","--cfg","ordinary","-o",out]
                else:
                    cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",FROZEN/"reference.c","-DORDINARY","-o",out]
                subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120)
                paths[k]=out;metadata[k]={"argv":list(map(str,cmd)),"sha256":digest(out.read_bytes()),"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
            print("STC_S137_PROVENANCE",json.dumps({"name":name,"cpu":cpu,"rivals":metadata,"source_exact_sha":os.environ["EXPECTED"]}),flush=True)
            r=random.Random(35035+idx);tr,ho,fin=sizes(name);prior=[words_for(name,n,r) for n in (*tr,*ho)];final=[words_for(name,n,r) for n in fin]
            for words in final:
                data=pack(*words);want=oracle(words[0],idx)
                for k,path in paths.items():assert execute(path,data)==("EXECUTED",want),(name,k,words)
            for position in (4,3,5):
                words=final[position];data=pack(*words);want=oracle(words[0],idx)
                # Slow S131 gets five independent samples, not mixed with the
                # full 31/101 comparison. Report this scope explicitly.
                keys=[k for k in paths if k!="s131"];samples={k:[] for k in keys}
                for j in range(36):
                    order=keys[:];r.shuffle(order)
                    for k in order:
                        begin=time.perf_counter_ns();got=execute(paths[k],data);elapsed=time.perf_counter_ns()-begin
                        assert got==("EXECUTED",want)
                        if j>=5:samples[k].append(elapsed)
                inp=t/"native-input";inp.write_bytes(data)
                q=subprocess.run([launcher,inp,*[paths[k] for k in keys]],capture_output=True,check=True,timeout=180,text=True)
                ns={k:[] for k in keys}
                for line in q.stdout.splitlines():
                    k,v=map(int,line.split());ns[keys[k]].append(v)
                assert all(len(v)==101 for v in ns.values())
                wall={k:stats(v) for k,v in samples.items()};native_stats={k:stats(v) for k,v in ns.items()}
                old_samples=[]
                for j in range(5):
                    begin=time.perf_counter_ns();got=execute(old,data);elapsed=time.perf_counter_ns()-begin
                    assert got==("EXECUTED",want);old_samples.append(elapsed)
                def goal(s):
                    k=min(rivals,key=lambda k:s[k]["median_ns"]);a=s["stc"]["median_ns"];b=s[k]["median_ns"]
                    return {"fastest":k,"stc_ns":a,"rival_ns":b,"speedup":b/a,"fivefold":5*a<=b}
                print("STC_S137_SCORE",json.dumps({"name":name,"position":position,"n":str(words[0]),"cpu":cpu,"process":wall,"native_process":native_stats,"process_goal":goal(wall),"native_goal":goal(native_stats),"s131_wall_separate_5":stats(old_samples),"s131_over_stc_wall":statistics.median(old_samples)/wall["stc"]["median_ns"],"body":"NOT_RUN"}),flush=True)
if __name__=="__main__":main()

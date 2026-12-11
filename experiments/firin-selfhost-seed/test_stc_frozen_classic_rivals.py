"""S136: frozen classic process/native process/compile audit. Body NOT_RUN."""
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
    shard=int(os.environ["SHARD"]);shards=int(os.environ["SHARDS"])
    assert 0<=shard<shards and len(NAMES)==len(set(NAMES))==130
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
        stagepaths={}
        # Accepted S134 pipe, not pending S135. Classical output is identical
        # to standalone S131. This prevents a concurrent GF2 candidate from
        # invalidating the independent classical baseline.
        for label,filename in (("driver","driver_bootstrap_gf2_jump.stc"),
                ("emitter","emit_bootstrap_lea_muladd_pipe_reap.stc"),
                ("rewrite","rewrite_bootstrap_gf2_jump_pipe.stc"),
                ("parser",P104),("lexer",LX104),
                ("framer","frame_bootstrap_native_argv.stc")):
            path=t/("native-"+label);put(path,compile_stc(native,source(filename)));stagepaths[label]=path
        env={"PATH":"","LANG":"C"}
        rivals=("gcc","clang","g++","clang++","rustc")
        keys=("stc",*rivals)
        launcher=t/"launcher"
        subprocess.run([os.getenv("CC","gcc"),"-std=c17","-O2",FROZEN/"launch.c","-o",launcher],check=True)
        def statns(a):
            assert a and all(x>0 for x in a)
            s=sorted(a);m=statistics.median(s)
            return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],
                    "p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
        def goal(stats):
            fastest=min(rivals,key=lambda k:stats[k]["median_ns"])
            best=stats[fastest]["median_ns"];actual=stats["stc"]["median_ns"]
            return {"fastest_rival":fastest,"rival_ns":best,"stc_ns":actual,
                    "speedup":best/actual,"fivefold":5*actual<=best}
        cpu=next((z.split(":",1)[1].strip() for z in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if z.startswith("model name")),"unknown")
        meta={"source_exact_sha":os.environ["EXPECTED"],"cpu":cpu,"seed":os.environ["CC"],
              "shard":shard,"shards":shards,
              "fixture_sha256":digest((FROZEN/"fixtures.py").read_bytes()),
              "reference_c_sha256":digest((FROZEN/"reference.c").read_bytes()),
              "reference_rs_sha256":digest((FROZEN/"reference.rs").read_bytes()),
              "components":{k:digest(v.read_bytes()) for k,v in stagepaths.items()},
              "rival_versions":{k:subprocess.check_output([k,"--version"],text=True).splitlines()[0] for k in rivals},
              "body_goal":"NOT_RUN","production":False}
        print("STC_S136_PROVENANCE",json.dumps(meta),flush=True)
        reports=[];checks=0
        for idx,name in enumerate(NAMES):
            if idx%shards!=shard:continue
            raw=fixture(name).encode();expected_elf=compile_stc(native,raw)
            work=t/("case-"+str(idx));work.mkdir()
            src=work/"input.stc";src.write_bytes(raw)
            paths={k:work/("exe-"+k) for k in keys}
            cmds={"stc":[stagepaths[k] for k in ("driver","emitter","rewrite","parser","lexer","framer")]+[src,paths["stc"].name]}
            renv=dict(os.environ,CASE=str(idx))
            for cc in rivals:
                if cc=="rustc":
                    cmds[cc]=[cc,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",FROZEN/"reference.rs","--cfg","ordinary","-o",paths[cc]]
                else:
                    cmds[cc]=[cc,"-O3","-march=native","-x","c++" if "++" in cc else "c",
                        "-std=c++20" if "++" in cc else "-std=c17",f"-DCASE={idx}",
                        FROZEN/"reference.c","-DORDINARY","-o",paths[cc]]
            hashes={};ct={k:[] for k in keys};crng=random.Random(100000+idx)
            for iteration in range(5):
                order=list(keys);crng.shuffle(order)
                for k in order:
                    paths[k].unlink(missing_ok=True)
                    begin=time.perf_counter_ns()
                    q=subprocess.run(cmds[k],cwd=work,env=env if k=="stc" else renv,capture_output=True,timeout=120)
                    elapsed=time.perf_counter_ns()-begin
                    assert q.returncode==0,(idx,name,k,q.stderr)
                    if k=="stc":
                        assert not q.stdout and not q.stderr
                        assert paths[k].read_bytes()==expected_elf
                        assert stat.S_IMODE(paths[k].stat().st_mode)==0o700
                    h=digest(paths[k].read_bytes())
                    if k in hashes:assert hashes[k]==h,(name,k,"compile nondeterminism")
                    hashes[k]=h
                    ct[k].append(elapsed)
            compile_stats={k:statns(v) for k,v in ct.items()}
            rng=random.Random(35035+idx)
            tr,ho,fin=sizes(name)
            prior=[words_for(name,n,rng) for n in (*tr,*ho)]
            final=[words_for(name,n,rng) for n in fin]
            assert len({pack(*x) for x in prior+final})==12 and len(final)==6
            # Require independent five-way exact parity on every final input.
            expected=[]
            for words in final:
                data=pack(*words);status,want=execute(paths["gcc"],data)
                assert status=="EXECUTED" and len(want)==8,(name,words,status)
                for k in keys:
                    assert execute(paths[k],data)==("EXECUTED",want),(name,k,words)
                    checks+=1
                expected.append(want)
            rows=[]
            for position in ((4,) if name=="empty" else (4,3,5)):
                words=final[position];data=pack(*words);want=expected[position]
                samples={k:[] for k in keys}
                for j in range(36):
                    order=list(keys);rng.shuffle(order)
                    for k in order:
                        begin=time.perf_counter_ns()
                        got=execute(paths[k],data)
                        elapsed=time.perf_counter_ns()-begin
                        assert got==("EXECUTED",want),(name,k,position)
                        if j>=5:samples[k].append(elapsed)
                inp=work/"native-input";inp.write_bytes(data)
                q=subprocess.run([launcher,inp,*[paths[k] for k in keys]],capture_output=True,check=True,timeout=180,text=True)
                native_samples={k:[] for k in keys}
                for line in q.stdout.splitlines():
                    k,v=map(int,line.split());assert 0<=k<len(keys) and v>0
                    native_samples[keys[k]].append(v)
                assert all(len(v)==101 for v in native_samples.values())
                wall={k:statns(v) for k,v in samples.items()};ns={k:statns(v) for k,v in native_samples.items()}
                row={"index":idx,"name":name,"position":position,"n":str(words[0]),"input":data.hex(),
                     "checksum":want.hex(),"process":wall,"native_process":ns,
                     "process_goal":goal(wall),"native_process_goal":goal(ns),"body_goal":"NOT_RUN"}
                print("STC_S136_CLASSIC_SCORE",json.dumps(row),flush=True);rows.append(row)
            report={"index":idx,"name":name,"source_sha256":digest(raw),
                    "final_inputs":[pack(*x).hex() for x in final],"final_checksums":[v.hex() for v in expected],
                    "compile_stats":compile_stats,"compile_goal":goal(compile_stats),
                    "commands":{k:list(map(str,v)) for k,v in cmds.items()},"elf_sha256":hashes,
                    "elf_bytes":{k:paths[k].stat().st_size for k in keys},"rows":rows}
            print("STC_S136_COMPILE_SCORE",json.dumps({k:v for k,v in report.items() if k!="rows"}),flush=True)
            reports.append(report)
        assert [r["index"] for r in reports]==[i for i in range(130) if i%shards==shard]
        scored=[r for r in reports if r["name"]!="empty"]
        timed=[row for r in scored for row in r["rows"]]
        allrows=[row for r in reports for row in r["rows"]]
        summary={**meta,"fixtures":len(reports),"correctness_executions":checks,
                 "scored_fixtures":len(scored),"scored_profiles":len(timed),
                 "calibration_profiles":len(allrows)-len(timed),
                 "process_timed":len(allrows)*6*31,"native_process_timed":len(allrows)*6*101,
                 "compile_timed":len(reports)*30,
                 "process_wins":sum(r["process_goal"]["speedup"]>1 for r in timed),
                 "native_process_wins":sum(r["native_process_goal"]["speedup"]>1 for r in timed),
                 "process_fivefold":sum(r["process_goal"]["fivefold"] for r in timed),
                 "native_process_fivefold":sum(r["native_process_goal"]["fivefold"] for r in timed),
                 "compile_fivefold":sum(r["compile_goal"]["fivefold"] for r in scored),
                 "body_goal":"NOT_RUN","full_fivefold_gate":"NO-GO"}
        pathlib.Path("/tmp/s136-classic.json").write_text(json.dumps({"summary":summary,"reports":reports},indent=2))
        print("STC_S136_SUMMARY",json.dumps(summary),flush=True)
if __name__=="__main__":main()

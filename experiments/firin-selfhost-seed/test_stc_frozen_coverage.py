"""S132: frozen V110/V117 native STC compatibility census, NOT speed acceptance."""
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
        cc=os.getenv("CC","gcc")
        meta={"source_exact_sha":os.environ["EXPECTED"],"seed":cc,"shard":shard,
              "shards":shards,"fixture_sha256":digest((FROZEN/"fixtures.py").read_bytes()),
              "reference_sha256":digest((FROZEN/"reference.c").read_bytes()),
              "gf2_frozen_sha256":digest(GF2.read_bytes()),
              "native_emitter_sha256":digest((native/"emitter").read_bytes()),
              "reference_version":subprocess.check_output([cc,"--version"],text=True).splitlines()[0],
              "cpu":next((x.split(":",1)[1].strip() for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),"unknown"),
              "scope":"fixed six final classic inputs and bounded original GF2 rows; correctness only",
              "production":False,"frozen_fivefold_gate":"NOT_RUN"}
        rows=[];gfrows=[]
        for idx,name in enumerate(NAMES):
            if idx%shards!=shard:continue
            raw=fixture(name).encode()
            rng=random.Random(35035+idx)
            tr,ho,fin=sizes(name)
            training_and_holdout=[words_for(name,n,rng) for n in (*tr,*ho)]
            final=[words_for(name,n,rng) for n in fin]
            assert len({pack(*x) for x in training_and_holdout+final})==12 and len(final)==6
            row={"index":idx,"name":name,"source_sha256":digest(raw),"source_bytes":len(raw),
                 "final_input_sha256":[digest(pack(*x)) for x in final],"cases":[]}
            try:status,elf=native_candidate(native,raw)
            except (AssertionError,ValueError,subprocess.TimeoutExpired) as e:
                status="COMPILER_EXCEPTION";elf=None;row["error"]=str(e)[:300]
            row["compile_status"]=status
            if elf is not None:
                target=t/"candidate";put(target,elf)
                row["elf_sha256"]=digest(elf);row["elf_bytes"]=len(elf)
                ref=t/"reference"
                cmd=[cc,"-O3","-march=native","-x","c","-std=c17",f"-DCASE={idx}",
                     "-DORDINARY",str(FROZEN/"reference.c"),"-o",str(ref)]
                subprocess.run(cmd,check=True,capture_output=True,timeout=120)
                row["reference_argv"]=cmd;row["reference_elf_sha256"]=digest(ref.read_bytes())
                for words in final:
                    data=pack(*words)
                    rs,want=execute(ref,data)
                    assert rs=="EXECUTED" and len(want)==8,(idx,name,rs)
                    observed,actual=execute(target,data)
                    result="PASS" if observed=="EXECUTED" and actual==want else "OUTPUT_MISMATCH" if observed=="EXECUTED" else observed
                    row["cases"].append({"n":str(words[0]),"input_sha256":digest(data),
                        "expected":want.hex(),"actual":actual.hex()[:64],"status":result})
                row["correctness"]="PASS" if all(c["status"]=="PASS" for c in row["cases"]) else "FAIL"
            else:
                row["correctness"]="BLOCKED"
            rows.append(row)
            print("STC_S132_CLASSIC_ROW",json.dumps(row),flush=True)
        if shard==0:
            pows=powers()
            gfstatus,gfelf=native_candidate(native,gf2_source(False).encode())
            gfpath=t/"gf2"
            if gfelf is not None:put(gfpath,gfelf)
            frozen=json.loads(GF2.read_text())
            assert len(frozen["rows"])==15
            for record in frozen["rows"]:
                data=bytes.fromhex(record["input"]);n,i,x=struct.unpack("<3Q",data)
                assert i==0 and str(n)==record["n"]
                want=pack(gf2_oracle(pows,n,x));assert want.hex()==record["checksum"]
                row={"n":str(n),"input_sha256":digest(data),"expected":want.hex(),
                     "compile_status":gfstatus,"iteration_budget":BUDGET}
                if gfelf is None:row["status"]="COMPILE_BLOCKED"
                elif n>BUDGET:row["status"]="BLOCKED_FULL_WIDTH_LOOP_BUDGET"
                else:
                    observed,actual=execute(gfpath,data)
                    row["actual"]=actual.hex()[:64]
                    row["status"]="PASS" if observed=="EXECUTED" and actual==want else "OUTPUT_MISMATCH" if observed=="EXECUTED" else observed
                if gfelf is not None:row["elf_sha256"]=digest(gfelf)
                gfrows.append(row)
                print("STC_S132_GF2_ROW",json.dumps(row),flush=True)
        assert [r["index"] for r in rows]==[i for i in range(130) if i%shards==shard]
        summary={**meta,"classic_fixture_count":len(rows),
                 "classic_compile":dict(Counter(r["compile_status"] for r in rows)),
                 "classic_correctness":dict(Counter(r["correctness"] for r in rows)),
                 "classic_cases":dict(Counter(c["status"] for r in rows for c in r["cases"])),
                 "gf2_cases":dict(Counter(r["status"] for r in gfrows))}
        report={"summary":summary,"classic":rows,"gf2":gfrows}
        pathlib.Path("/tmp/s132-coverage.json").write_text(json.dumps(report,indent=2))
        print("STC_S132_CENSUS",json.dumps(summary),flush=True)
if __name__=="__main__":main()

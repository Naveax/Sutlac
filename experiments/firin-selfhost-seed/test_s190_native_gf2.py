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
        # Opt-in direct STC sources; no rewrite or default pipeline change.
        import math,statistics,re
        from test_v108 import step,apply,compose
        pows=powers()
        for j in range(64):assert gf2_oracle(pows,MAX,1<<j)==1<<j
        variants={"s135":"gf2_adaptive_kernel.stc","w2":"gf2_window2_kernel.stc","w4":"gf2_window4_kernel.stc"}
        paths={}
        pins={"w2":"79d132c7b2821ec9f4d8c506752f344721feb8ad44ff55fab36091c81762666b","w4":"e6173da1576641505c67155446a6aedfd6579b2fb9a44447f5a64c9bac003907"}
        # Every emitted lookup constant is independently checked on all basis vectors.
        basis=[[1<<k for k in range(64)]]
        for _ in range(63):basis.append([step(x) for x in basis[-1]])
        for label,w in (("w2",2),("w4",4)):
            raw=(ROOT/variants[label]).read_bytes()
            assert digest(raw)==pins[label]
            coeff=[int(v) for v in re.findall(rb"^set p=(\d+)$",raw,re.M)]
            assert len(coeff)==2*(64//w)*((1<<w)-1)
            z=checks=0
            for rev in (False,True):
                for k in range(64//w):
                    for digit in range(1,1<<w):
                        p=coeff[z];z+=1;n=digit<<(w*k)
                        if rev:n=MAX-n
                        for bit in range(64):
                            observed=0
                            for j in range(64):
                                if p>>j&1:observed^=basis[j][bit]
                            assert observed==gf2_oracle(pows,n,1<<bit),(label,rev,k,digit,bit)
                            checks+=1
            print("STC_S190_TABLE",json.dumps({"variant":label,"basis_checks":checks,"source_sha256":pins[label]}),flush=True)
        for label,name in variants.items():
            raw=source(name);st,ir=parser(native,raw);assert st==0,(label,st)
            st,elf=run(native/"emitter",ir);assert st==0,(label,st)
            assert compile_stc(native,raw)==elf
            path=t/label;put(path,elf);paths[label]=path
            print("STC_S190_ELF",json.dumps({"variant":label,"bytes":len(elf),"sha256":digest(elf)}),flush=True)
        frozen=json.loads(GF2.read_text());assert len(frozen["rows"])==15
        r=random.Random(190)
        rows=[(n,i,x) for n in (0,1,8,16,17,31,32,63,64,127,128,255,256,257,32749,1<<40,1<<63,MAX-2,MAX-1,MAX) for i in (0,1,n,MAX) for x in (0,1,MAX,r.getrandbits(64))]
        rows += [tuple(r.getrandbits(64) for _ in range(3)) for _ in range(256)]
        for n,i,x in rows:
            data=pack(n,i,x);want=pack(gf2_oracle(pows,max(0,n-i),x))
            for label,path in paths.items():assert execute(path,data)==("EXECUTED",want),(label,n,i,x)
        for record in frozen["rows"]:
            data=bytes.fromhex(record["input"]);n,i,x=struct.unpack("<3Q",data)
            want=pack(gf2_oracle(pows,max(0,n-i),x));assert want.hex()==record["checksum"]
            for label,path in paths.items():assert execute(path,data)==("EXECUTED",want),(label,n,i,x)
        print("STC_S190_ACCEPT",json.dumps({"native_oracle":3*(len(rows)+15),"rows":len(rows),"frozen":15,"source_exact_sha":os.environ["EXPECTED"],"runtime_C":False,"runtime_Python":False,"production":False}),flush=True)
        # Exact frozen reference code, unchanged input corpus. Process boundaries only.
        def inv(x):
            for k in (17,34):x^=(x<<k)&MAX
            for k in (7,14,28,56):x^=x>>k
            for k in (13,26,52):x^=(x<<k)&MAX
            return x
        back=[[inv(1<<i) for i in range(64)]]
        for _ in range(63):back.append(compose(back[-1],back[-1]))
        for a,b in zip(pows,back):
            for j in range(64):assert apply(a,b[j])==1<<j
        c="#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n#include <stdint.h>\n"
        rs=""
        for name,table in (("FWD",pows),("INV",back)):
            c+=f"static const uint64_t {name}[64][64]={{\n"+",\n".join("{"+",".join(f"UINT64_C(0x{x:016x})" for x in row)+"}" for row in table)+"};\n"
            rs+=f"static {name}:[[u64;64];64]=[\n"+",\n".join("["+",".join(f"0x{x:016x}" for x in row)+"]" for row in table)+"];\n"
        cp=t/"gf2.c";rp=t/"gf2.rs"
        cp.write_text(c+(FROZEN/"gf2_ref.c").read_text())
        rp.write_text(rs+(FROZEN/"gf2_ref.rs").read_text())
        rivals=("gcc","clang","g++","clang++","rustc");meta={}
        for cc in rivals:
            out=t/("rival-"+cc)
            if cc=="rustc":cmd=[cc,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",rp,"--cfg","ordinary","-o",out]
            else:cmd=[cc,"-O3","-march=native","-x","c++" if "++" in cc else "c","-std=c++20" if "++" in cc else "-std=c17",cp,"-DORDINARY","-o",out]
            subprocess.run(cmd,check=True,capture_output=True,timeout=120);paths[cc]=out
            meta[cc]={"argv":list(map(str,cmd)),"sha256":digest(out.read_bytes()),"version":subprocess.check_output([cc,"--version"],text=True).splitlines()[0]}
        launcher=t/"launcher";subprocess.run([os.environ["CC"],"-std=c17","-O2",ROOT/"launch_s171.c","-o",launcher],check=True)
        def stats(a):
            s=sorted(a);m=statistics.median(s)
            return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
        cpu=next((s.split(":",1)[1].strip() for s in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),"unknown")
        print("STC_S190_RIVALS",json.dumps({"cpu":cpu,"meta":meta,"c_sha256":digest(cp.read_bytes()),"rust_sha256":digest(rp.read_bytes()),"kernel":"NOT_RUN","production":False}),flush=True)
        for record in frozen["rows"]:
            data=bytes.fromhex(record["input"]);want=bytes.fromhex(record["checksum"]);keys=list(paths);wall={k:[] for k in keys};ns={k:[] for k in keys}
            for k,path in paths.items():assert execute(path,data)==("EXECUTED",want),(k,record["n"])
            for j in range(36):
                order=keys[:];r.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();got=execute(paths[k],data);elapsed=time.perf_counter_ns()-start
                    assert got==("EXECUTED",want)
                    if j>=5:wall[k].append(elapsed)
            inp=t/"native-input";inp.write_bytes(data)
            q=subprocess.run([launcher,inp,*[paths[k] for k in keys]],capture_output=True,check=True,timeout=180,text=True)
            for line in q.stdout.splitlines():
                k,v=map(int,line.split());assert 0<=k<len(keys) and v>0;ns[keys[k]].append(v)
            assert all(len(v)==101 for v in ns.values())
            print("STC_S190_SCORE",json.dumps({"n":record["n"],"input_sha256":digest(data),"process":{k:stats(v) for k,v in wall.items()},"native_process":{k:stats(v) for k,v in ns.items()},"kernel":"NOT_RUN","production":False}),flush=True)
if __name__=="__main__":main()

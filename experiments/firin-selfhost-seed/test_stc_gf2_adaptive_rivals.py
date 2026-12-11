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
        # Independent parser check: compare actual native parser outputs to
        # literal guard and replacement IR, not a Python-generated compiler.
        original=gf2_source(False).encode()
        status,orig_ir=parser(native,original)
        assert status==0
        guard=pack(0,0,0,34,11,0,7,0,11,0,7,1,11,0,7,2,6,1,6,0,12,0,15,30,6,2,6,2,25,13,5,0,8,2,6,2,6,2,26,7,5,0,8,2,6,2,6,2,25,17,5,0,8,2,6,1,1,1,2,0,8,1,16,6,6,2,9,0,1,0,10,0)
        assert orig_ir==guard,("guard IR mismatch",list(struct.unpack("<"+"Q"*(len(orig_ir)//8),orig_ir)))
        kernel=source("gf2_adaptive_kernel.stc")
        status,kernel_ir=parser(native,kernel)
        assert status==0
        stage=t/"gf2-rewrite"
        put(stage,compile_stc(native,source("rewrite_bootstrap_gf2_adaptive.stc")))
        stage2=compile_stc(native,source("rewrite_bootstrap_gf2_adaptive.stc"))
        assert stage.read_bytes()==stage2
        assert run(stage,orig_ir)==(0,kernel_ir),("native rewrite differs from independently parsed STC kernel",len(kernel_ir))
        # All polynomial identities are tested on every basis vector.
        table=["2","4","16","256","65536","4294967296","89742840624656897","2715860278757781212","13331261877906163801","11343782569139889581","6000973328857673655","17500720140713242615","15932247431160664831","11400146417330888396","11496619353375804604","4977621457410096412","1383106058316330306","13238739324702982645","14694680054310290520","11208993288120306907","13509748276211803682","9524623054256282761","12531523347639951341","7698671093316662488","9357089688438911139","233416285305013230","14842993865110458116","9172089597116719574","8191727180136083573","5189844452323814857","803383972832939612","12446055306991744664","12351866746500667848","12949663283159988136","7641890484293520145","9717795629585178865","9380218857902234347","5362381284379461021","13138975953605359885","4028114769992427288","17108099423085068062","12363583262978667570","7651851355930095163","86539007451531566","5856396315942735792","17301264219640014640","11229475116336266168","8477241501938821448","1836082239238088781","3091633065793345405","1828664638512098159","17896654693673589976","11351766128753560022","6272708842384983774","4166577927900315021","4534213670587479656","9147984341576080705","410756119415123429","7117431644726406786","13202148581468915808","2882102440355509710","146633534980449062","8527440398346053506","12037690243958890829"].copy()
        table=[int(v) for v in table]
        pows=powers()
        from test_v108 import step,apply
        for p,m in zip(table,pows):
            for j in range(64):
                x=1<<j;z=0
                for k in range(64):
                    if p>>k&1:z^=x
                    x=step(x)
                assert z==m[j]
        # Prove the period for all basis vectors, not merely frozen inputs.
        from test_v108 import compose
        for j in range(64):
            assert gf2_oracle(pows,MAX,1<<j)==1<<j
        def inverse_step(x):
            for k in (17,34):x^=(x<<k)&MAX
            for k in (7,14,28,56):x^=x>>k
            for k in (13,26,52):x^=(x<<k)&MAX
            return x
        inverse_pows=[[inverse_step(1<<j) for j in range(64)]]
        for _ in range(63):inverse_pows.append(compose(inverse_pows[-1],inverse_pows[-1]))
        inverse_table=[int(x) for x in ["9268243457167104256","4634121728583552128","1158530432145888032","72408152009118002","3618443605951729557","10744737587454633996","2489688242013719286","15275614901108715998","11158179454624708902","13857634530771141573","7309307671298288541","13305204671893994055","6808660308773426747","14373636065524718127","12935061575672417591","10545769728387685476","13028830509453950336","10156493459711757387","3327663430740287161","5162448263801726365","3854711668255107693","5649257296298578867","3455184617993054679","4250363996817491407","17587493171209391863","15889038872874833654","5610040086025384132","291429685305488840","10366081126249473046","1303310761401257050","15727332485709514727","5210386900125961377","1038793709081266148","4507098988816330086","9427325808641070168","13054896509303918355","7917634084218716434","9128959673957376617","9463328451878453086","476123195939135620","6218170244458142058","7896101155598248348","14594160212226573847","17138895666810701057","3782946042192791010","4381762525538158546","12505804148272123423","13624436488507990674","1648666435305592966","1564025049486671404","16201390253239351987","10253052247759108894","13834165348006846166","5445272313081934121","8899866050369885956","17902521090299787533","6984536962697733843","3834698244835416390","14607078282372779447","10323087346052709445","4916126808193465977","11821220494293356336","4994938357685173311","15210997825730374054"]]
        for p,m in zip(inverse_table,inverse_pows):
            for j in range(64):
                x=1<<j;z=0
                for k in range(64):
                    if p>>k&1:z^=x
                    x=step(x)
                assert z==m[j]
        # Strict byte-preserving fallback including malformed/truncated/trailing IR.
        mutants=[b"",orig_ir+b"\x00",orig_ir+b"\xff"*9]
        mutants.extend(orig_ir[:i] for i in range(len(orig_ir)))
        for i in range(len(orig_ir)):
            a=bytearray(orig_ir);a[i]^=1;mutants.append(bytes(a))
        for raw in (gf2_source(True).encode(),original.replace(b"shl64(x,13)",b"shl64(x,12)"),
                    original.replace(b"write64 x",b"write64 i"),b"exit 0\n"):
            st,out=parser(native,raw);assert st==0;mutants.append(out)
        for raw in mutants:assert run(stage,raw)==(0,raw),("fallback",len(raw))
        st,elf=run(native/"emitter",kernel_ir);assert st==0
        target=t/"jump";put(target,elf)
        # Verify the native rewrite output was actually emitted and executed.
        st,rewritten=run(stage,orig_ir);assert st==0
        st,elf2=run(native/"emitter",rewritten);assert st==0 and elf==elf2
        st,oldelf=run(native/"emitter",orig_ir);assert st==0 and oldelf!=elf
        frozen=json.loads(GF2.read_text());assert len(frozen["rows"])==15
        count=0
        for record in frozen["rows"]:
            data=bytes.fromhex(record["input"]);n,i,x=struct.unpack("<3Q",data)
            want=pack(gf2_oracle(pows,max(0,n-i),x));assert want.hex()==record["checksum"]
            assert execute(target,data)==("EXECUTED",want),(n,i,x)
            print("STC_S135_GF2_FROZEN_ROW",json.dumps({"n":str(n),"status":"PASS","expected":want.hex(),"input_sha256":digest(data)}),flush=True)
            count+=1
        rng=random.Random(0x133)
        cases=0
        for n in (0,1,8,63,64,65,127,128,255,256,257,32749,1<<20,1<<40,1<<63,(1<<63)-1,MAX-33,MAX-32,MAX-1,MAX):
            for i in (0,1,n,MAX):
                for x in (0,1,MAX,rng.getrandbits(64)):
                    data=pack(n,i,x);want=pack(gf2_oracle(pows,max(0,n-i),x))
                    assert execute(target,data)==("EXECUTED",want),(n,i,x)
                    cases+=1
        for _ in range(128):
            n,i,x=(rng.getrandbits(64) for _ in range(3))
            assert execute(target,pack(n,i,x))==("EXECUTED",pack(gf2_oracle(pows,max(0,n-i),x)))
            cases+=1
        print("STC_S135_GF2_ACCEPT",json.dumps({"frozen":count,"boundary_and_random":cases,
            "polynomial_basis_checks":8192,"period_basis_checks":64,"fallback_exact":len(mutants),
            "native_rewrite_sha256":digest(stage.read_bytes()),"native_kernel_sha256":digest(elf),
            "native_kernel_bytes":len(elf),"original_elf_bytes":len(oldelf),
            "source_exact_sha":os.environ["EXPECTED"],"production":False,
            "frozen_fivefold_gate":"NOT_RUN"}),flush=True)
        # Native compiler end-to-end: no Python, shell, or C compiler in PATH.
        import stat,math,statistics
        stagepaths={}
        for label,filename in (("driver","driver_bootstrap_gf2_jump.stc"),
                ("emitter","emit_bootstrap_lea_muladd_pipe_reap.stc"),
                ("rewrite","rewrite_bootstrap_gf2_adaptive_pipe.stc"),
                ("parser",P104),("lexer",LX104),
                ("framer","frame_bootstrap_native_argv.stc")):
            path=t/("native-"+label);put(path,compile_stc(native,source(filename)));stagepaths[label]=path
        env={"PATH":"","LANG":"C"}
        sourcepath=t/"compile.stc"
        def native_cmd(name):
            return [stagepaths[k] for k in ("driver","emitter","rewrite","parser","lexer","framer")]+[sourcepath,name]
        def native_compile(raw,name):
            sourcepath.write_bytes(raw)
            q=subprocess.run(native_cmd(name),cwd=t,env=env,capture_output=True,timeout=90)
            return q,t/name
        q,compiled=native_compile(original,"gf2-native")
        assert (q.returncode,q.stdout,q.stderr)==(0,b"",b"") and compiled.read_bytes()==elf
        assert stat.S_IMODE(compiled.stat().st_mode)==0o700
        # All classical fixtures retain byte-identical emitter output.
        classic=0
        for idx,name in enumerate(NAMES):
            raw=fixture(name).encode()
            q,path=native_compile(raw,"classic-"+str(idx))
            assert (q.returncode,q.stdout,q.stderr)==(0,b"",b""),(name,q.returncode,q.stderr)
            assert path.read_bytes()==compile_stc(native,raw),name
            classic+=1
        assert classic==130
        rejected=0
        for idx,raw in enumerate((b"let x=\nexit 0\n",b"exit 0\n"+b" "*(65537-7))):
            q,path=native_compile(raw,"bad-"+str(idx))
            assert q.returncode!=0 and not path.exists() and not q.stdout and not q.stderr
            rejected+=1
        keep=t/"keep";keep.write_bytes(b"SENTINEL")
        q,path=native_compile(original,"keep")
        assert q.returncode!=0 and path.read_bytes()==b"SENTINEL"
        print("STC_S135_NATIVE_PIPE_ACCEPT",json.dumps({"classic_exact":classic,
            "gf2_native_elf_sha256":digest(compiled.read_bytes()),"invalid_rejected":rejected,
            "collision_preserved":True,"runtime_C":False,"runtime_Python":False,
            "runtime_shell":False,"components":{k:digest(v.read_bytes()) for k,v in stagepaths.items()},
            "production":False}),flush=True)
        if len(sys.argv)>2 and sys.argv[2]=="rivals":
            # Reproduce the V117 strong forward/inverse matrix references.
            def inv(x):
                for k in (17,34):x^=(x<<k)&MAX
                for k in (7,14,28,56):x^=x>>k
                for k in (13,26,52):x^=(x<<k)&MAX
                return x
            from test_v108 import compose
            back=[[inv(1<<i) for i in range(64)]]
            for _ in range(63):back.append(compose(back[-1],back[-1]))
            for a,b in zip(pows,back):
                for j in range(64):assert apply(a,b[j])==1<<j
            c="#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n/* generated exact GF2 matrix powers, no profile */\n#include <stdint.h>\n"
            rs="// generated exact GF2 matrix powers, no profile\n"
            for name,table in (("FWD",pows),("INV",back)):
                c+=f"static const uint64_t {name}[64][64]={{\n"+",\n".join("{"+",".join(f"UINT64_C(0x{x:016x})" for x in row)+"}" for row in table)+"};\n"
                rs+=f"static {name}:[[u64;64];64]=[\n"+",\n".join("["+",".join(f"0x{x:016x}" for x in row)+"]" for row in table)+"];\n"
            cp=t/"gf2.c";rp=t/"gf2.rs"
            cp.write_text(c+(FROZEN/"gf2_ref.c").read_text())
            rp.write_text(rs+(FROZEN/"gf2_ref.rs").read_text())
            rivals=("gcc","clang","g++","clang++","rustc")
            paths={"stc":compiled};commands={};meta={}
            for cc in rivals:
                out=t/("rival-"+cc)
                if cc=="rustc":
                    cmd=[cc,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",rp,"--cfg","ordinary","-o",out]
                else:
                    cmd=[cc,"-O3","-march=native","-x","c++" if "++" in cc else "c","-std=c++20" if "++" in cc else "c17",cp,"-DORDINARY","-o",out]
                # The historical C flag is -std=c17, not a bare c17 argument.
                cmd=["-std=c17" if x=="c17" else x for x in cmd]
                subprocess.run(cmd,check=True,capture_output=True,timeout=120)
                paths[cc]=out;commands[cc]=cmd
                meta[cc]={"argv":list(map(str,cmd)),"version":subprocess.check_output([cc,"--version"],text=True).splitlines()[0],"sha256":digest(out.read_bytes())}
            launcher=t/"launcher"
            subprocess.run([os.getenv("CC","gcc"),"-std=c17","-O2",FROZEN/"launch.c","-o",launcher],check=True)
            def statns(a):
                s=sorted(a);m=statistics.median(s)
                return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
            def goal(stats):
                fastest=min(rivals,key=lambda k:stats[k]["median_ns"])
                best=stats[fastest]["median_ns"];actual=stats["stc"]["median_ns"]
                return {"fastest_rival":fastest,"rival_ns":best,"stc_ns":actual,"speedup":best/actual,"fivefold":5*actual<=best}
            cpu=next((z.split(":",1)[1].strip() for z in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if z.startswith("model name")),"unknown")
            print("STC_S135_RIVAL_PROVENANCE",json.dumps({"source_exact_sha":os.environ["EXPECTED"],"cpu":cpu,
                  "seed":os.environ["CC"],"rivals":meta,"gf2_c_sha256":digest(cp.read_bytes()),
                  "gf2_rs_sha256":digest(rp.read_bytes()),"stc_elf_sha256":digest(compiled.read_bytes()),
                  "body_timing":"NOT_IMPLEMENTED","production":False}),flush=True)
            # Compile timing excludes the Stage0/bootstrap and independent reference generation.
            sourcepath.write_bytes(original);crng=random.Random(0x134C)
            compile_times={k:[] for k in paths}
            for iteration in range(5):
                order=list(paths);crng.shuffle(order)
                for k in order:
                    if k=="stc":
                        name="compile-sample-"+str(iteration)
                        begin=time.perf_counter_ns()
                        q=subprocess.run(native_cmd(name),cwd=t,env=env,capture_output=True,timeout=90)
                        elapsed=time.perf_counter_ns()-begin
                        assert (q.returncode,q.stdout,q.stderr)==(0,b"",b"")
                        assert (t/name).read_bytes()==elf
                    else:
                        paths[k].unlink()
                        begin=time.perf_counter_ns();subprocess.run(commands[k],check=True,capture_output=True,timeout=120)
                        elapsed=time.perf_counter_ns()-begin
                        assert digest(paths[k].read_bytes())==meta[k]["sha256"]
                    compile_times[k].append(elapsed)
            cs={k:statns(v) for k,v in compile_times.items()}
            print("STC_S135_COMPILE_SCORE",json.dumps({"stats":cs,"goal":goal(cs)}),flush=True)
            old_kernel=t/"s133-control"
            put(old_kernel,compile_stc(native,source("gf2_jump_kernel.stc")))
            assert digest(old_kernel.read_bytes())=="ced2e34033af9cb68e1ab609f86c108f9fdc63dac6d651ac42e2c2c6fe5770f5"
            paths["stc_s133"]=old_kernel
            rng=random.Random(110110);rows=[]
            for record in frozen["rows"]:
                data=bytes.fromhex(record["input"]);want=bytes.fromhex(record["checksum"])
                for k,path in paths.items():assert execute(path,data)==("EXECUTED",want),(k,record["n"])
                samples={k:[] for k in paths}
                for j in range(36):
                    order=list(paths);rng.shuffle(order)
                    for k in order:
                        begin=time.perf_counter_ns();observed=execute(paths[k],data);elapsed=time.perf_counter_ns()-begin
                        assert observed==("EXECUTED",want)
                        if j>=5:samples[k].append(elapsed)
                inp=t/"native-input";inp.write_bytes(data)
                keys=list(paths)
                q=subprocess.run([launcher,inp,*[paths[k] for k in keys]],capture_output=True,check=True,timeout=180,text=True)
                native_samples={k:[] for k in keys}
                for line in q.stdout.splitlines():
                    k,v=map(int,line.split());assert 0<=k<len(keys) and v>0
                    native_samples[keys[k]].append(v)
                assert all(len(v)==101 for v in native_samples.values())
                wall={k:statns(v) for k,v in samples.items()}
                native_stats={k:statns(v) for k,v in native_samples.items()}
                row={"n":record["n"],"input":record["input"],"checksum":record["checksum"],
                     "process":wall,"native_process":native_stats,
                     "process_goal":goal(wall),"native_process_goal":goal(native_stats),
                     "s133_over_s135_wall":wall["stc_s133"]["median_ns"]/wall["stc"]["median_ns"],
                     "s133_over_s135_native":native_stats["stc_s133"]["median_ns"]/native_stats["stc"]["median_ns"],"body_goal":"NOT_RUN"}
                rows.append(row)
                print("STC_S135_GF2_SCORE",json.dumps(row),flush=True)
            summary={"profiles":len(rows),"process_timed":len(rows)*7*31,"native_process_timed":len(rows)*7*101,
                  "compile_timed":6*5,"process_fivefold":sum(r["process_goal"]["fivefold"] for r in rows),
                  "native_process_fivefold":sum(r["native_process_goal"]["fivefold"] for r in rows),
                  "compile_fivefold":goal(cs)["fivefold"],"body_goal":"NOT_RUN",
                  "full_fivefold_gate":"NO-GO","production":False}
            print("STC_S135_GF2_SUMMARY",json.dumps(summary),flush=True)
if __name__=="__main__":main()

"""S138: isolated native benchmark emitter and raw-clock GF2/array body audit."""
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
        import math,statistics
        names=(LEX,P107,"emit_bootstrap_bench_clock.stc")
        timer=build(native,t/"clock-bootstrap",names)
        timer=build(timer,t/"clock-native",names)
        timer=exact_rebuild(timer,t/"clock-fixed",names)
        timer=exact_rebuild(timer,t/"clock-fixed2",names)
        # A test-only IR transformation; all native executable bytes are emitted
        # by the self-hosted STC benchmark emitter. No generated C or ELF patching.
        def split_ir(raw):
            words=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            na=words[0];pos=na+2;nf=words[na+1];prefix=words[:pos]
            start=0
            for f in range(nf+1):
                argc,count=words[pos:pos+2]
                ops=[tuple(words[k:k+2]) for k in range(pos+2,pos+2+2*count,2)]
                if f<nf:
                    prefix+=words[pos:pos+2+2*count];start+=count
                    pos+=2+2*count
                else:
                    assert argc==0 and pos+2+2*count==len(words)
                    return prefix,start,ops
            raise AssertionError("missing main")
        def assemble(prefix,ops):
            return pack(*prefix,0,len(ops),*(v for pair in ops for v in pair))
        def timed_ir(raw,inputs):
            prefix,base,ops=split_ir(raw)
            assert ops[-3:]==[(9,0),(1,0),(10,0)]
            assert all(ops[2*k:2*k+2]==[(11,0),(7,k)] for k in range(inputs))
            begin=2*inputs;stop=len(ops)-3
            assert begin<stop and all(op!=11 for op,v in ops[begin:])
            def remap(target):
                j=target-base
                assert begin<=j<stop
                return target+1
            new=[]
            for j,(op,v) in enumerate(ops):
                if j==begin:new.append((41,0))
                if j==stop:new.append((42,0))
                if op in (15,16):v=remap(v)
                new.append((op,v))
                if j==stop:new.extend(((43,0),(9,0)))
            return assemble(prefix,new)
        def make(raw,inputs,name):
            st,ir=parser(native,raw);assert st==0
            st,plain=run(timer/"emitter",ir);assert st==0
            assert plain==compile_stc(native,raw),("noninstrumented parity",name)
            marked=timed_ir(ir,inputs)
            st,elf=run(timer/"emitter",marked);assert st==0
            assert bytes.fromhex("b8e4000000bf04000000") in elf
            assert elf.count(bytes.fromhex("b8e4000000bf04000000"))==2
            path=t/name;put(path,elf)
            return path,marked
        def measured(path,data,expected):
            status,out=run(path,data)
            assert status==0 and len(out)==16 and out[:8]==expected,(path,status,out.hex(),expected.hex())
            ns=struct.unpack_from("<Q",out,8)[0]
            assert 0<ns<10**10
            return ns
        smoke=b"let x=input64\nlet i=0\nwhile i<x\nset i=i+1\nend\nwrite64 i\nexit 0\n"
        path,marked=make(smoke,1,"timed-smoke")
        for n in (0,1,127,100000):
            measured(path,pack(n),pack(n))
        prefix,base,ops=split_ir(marked)
        invalid=[]
        for op in (41,42,43):
            idx=next(i for i,pair in enumerate(ops) if pair[0]==op)
            x=ops[:];x[idx]=(op,1);invalid.append(assemble(prefix,x))
            x=ops[:];x[idx]=(1,0);invalid.append(assemble(prefix,x))
        for raw in invalid:
            status,out=run(timer/"emitter",raw);assert status!=0 and not out
        # Noninstrumented compiler parity for every original fixture.
        for name in NAMES:
            raw=fixture(name).encode();st,ir=parser(native,raw);assert st==0
            assert run(timer/"emitter",ir)==(0,compile_stc(native,raw)),name
        cases=[("array",source("array_affine_sum.stc"),1,0),
               ("array_state",source("array_affine_state.stc"),1,1),
               ("gf2",source("gf2_adaptive_kernel.stc"),3,None)]
        rivals=("gcc","clang","g++","clang++","rustc")
        pows=powers()
        from test_v108 import apply,compose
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
        def stats(a):
            s=sorted(a);m=statistics.median(s)
            return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
        cpu=next((x.split(":",1)[1].strip() for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),"unknown")
        count=0;five=0
        for label,raw,inputs,idx in cases:
            target,_=make(raw,inputs,"body-"+label)
            paths={"stc":target};commands={}
            for cc in rivals:
                exe=t/(label+"-"+cc)
                if cc=="rustc":
                    cmd=[cc,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",rp if idx is None else FROZEN/"reference.rs","-o",exe]
                else:
                    cmd=[cc,"-O3","-march=native","-x","c++" if "++" in cc else "c",
                         "-std=c++20" if "++" in cc else "-std=c17"]
                    if idx is not None:cmd.append(f"-DCASE={idx}")
                    cmd.extend((cp if idx is None else FROZEN/"reference.c","-o",exe))
                subprocess.run(cmd,env=dict(os.environ,CASE=str(idx or 0)),check=True,capture_output=True,timeout=120)
                paths[cc]=exe;commands[cc]={"argv":list(map(str,cmd)),"sha256":digest(exe.read_bytes()),
                     "version":subprocess.check_output([cc,"--version"],text=True).splitlines()[0]}
            print("STC_S138_BODY_PROVENANCE",json.dumps({"label":label,"cpu":cpu,"source_exact_sha":os.environ["EXPECTED"],
                "stc_source_sha256":digest(raw),"stc_elf_sha256":digest(target.read_bytes()),"rivals":commands,
                "timer_emitter_sha256":digest((timer/"emitter").read_bytes()),"clock":"CLOCK_MONOTONIC_RAW syscall",
                "scope":"after inputs through result expression; no process or output I/O, timer overhead included"}),flush=True)
            if idx is None:
                rows=[(r["n"],bytes.fromhex(r["input"]),bytes.fromhex(r["checksum"])) for r in json.loads(GF2.read_text())["rows"]]
            else:
                rng=random.Random(35035+idx);tr,ho,fin=sizes(label);prior=[words_for(label,n,rng) for n in (*tr,*ho)];final=[words_for(label,n,rng) for n in fin]
                ordinary=t/("ordinary-"+label);put(ordinary,compile_stc(native,raw))
                rows=[]
                for pos in (4,3,5):
                    data=pack(*final[pos]);status,want=execute(ordinary,data);assert status=="EXECUTED"
                    rows.append((str(final[pos][0]),data,want))
            rng=random.Random(0x138)
            for n,data,want in rows:
                a={k:[] for k in paths}
                for iteration in range(106):
                    order=list(paths);rng.shuffle(order)
                    for k in order:
                        v=measured(paths[k],data,want)
                        if iteration>=5:a[k].append(v)
                results={k:stats(v) for k,v in a.items()}
                best=min(rivals,key=lambda k:results[k]["median_ns"])
                ns=results["stc"]["median_ns"];rival=results[best]["median_ns"];passed=5*ns<=rival
                count+=1;five+=passed
                print("STC_S138_BODY_SCORE",json.dumps({"label":label,"n":n,"cpu":cpu,"input":data.hex(),"checksum":want.hex(),
                    "stats":results,"stc_ns":ns,"fastest":best,"rival_ns":rival,"speedup":rival/ns,"fivefold":passed}),flush=True)
        assert count==21
        print("STC_S138_BODY_ACCEPT",json.dumps({"profiles":count,"fivefold":five,"raw_samples":count*6*101,
            "unmarked_classic_exact":130,"invalid_marker_rejected":len(invalid),"clock_smoke":4,
            "timer_emitter_sha256":digest((timer/"emitter").read_bytes()),"production":False}),flush=True)
if __name__=="__main__":main()

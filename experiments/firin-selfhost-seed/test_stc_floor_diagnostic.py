"""S140: isolate S139 native differential failure; no false acceptance."""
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
        def fs(n,m,a,b):
            acc=0
            while True:
                q,a=divmod(a,m);acc+=n*(n-1)//2*q
                q,b=divmod(b,m);acc+=n*q
                y=a*n+b
                if y<m:return acc
                n,b=divmod(y,m);m,a=a,m
        def oracle(n,a,b,c,d):
            x=(a*b+c*d)&MAX;stride=(b+d)&MAX
            return pack(sum((fs(n,1<<bit,stride,x)&1)<<bit for bit in range(64)))
        def brute(n,a,b,c,d):
            x=(a*b+c*d)&MAX;stride=(b+d)&MAX;z=0
            for _ in range(n):z^=x;x=(x+stride)&MAX
            return pack(z)
        kernel=source("xor_progression_floor.stc")
        st,ir=parser(native,kernel);assert st==0
        modes={"s131":native/"emitter","s107":s107/"emitter"}
        for label in ("nofuse","nohome","raw","nopow"):
            p=t/label;put(p,compile_stc(native,source("diag_s140_"+label+".stc")));modes[label]=p
        fail=(256,6250411408478653282,974152318281172293,3841895690148760537,17472591755428379324)
        assert brute(*fail)==oracle(*fail)
        probes=[fail,(256,0,1,0,0),(256,1,1,0,0),(257,1,1,0,0),(256,MAX,1,0,0),(256,1,22,0,0),
                (256,1,0x9e3779b97f4a7c15,0,0),(256,MAX,MAX,0,0),(MAX,1,1,0,0)]
        # Each candidate is checked against the same independent oracle. A
        # failure remains visible, even if a less-optimized emitter passes.
        results={}
        for label,emitter in modes.items():
            st,elf=run(emitter,ir)
            assert st==0,(label,st)
            exe=t/("kernel-"+label);put(exe,elf)
            rows=[]
            for words in probes:
                want=oracle(*words);got=execute(exe,pack(*words))
                rows.append({"input":[str(v) for v in words],"status":got[0],"actual":got[1].hex(),"expected":want.hex(),"pass":got==("EXECUTED",want)})
            results[label]=rows
            print("STC_S140_DIAG",json.dumps({"label":label,"emitter_sha256":digest(emitter.read_bytes()),"elf_sha256":digest(elf),
                "rows":rows,"passes":sum(x["pass"] for x in rows)}),flush=True)
        # Instrument the native kernel with a bounded per-bit trace of the
        # final parity and progression result. No changes to arithmetic.
        trace=kernel.replace(b"if p==1\nset s=s^bit\nend\n",b"write64 bit\nwrite64 p\nif p==1\nset s=s^bit\nend\n")
        assert trace!=kernel
        st,tr=parser(native,trace);assert st==0
        for label in ("s131","raw","nopow"):
            st,elf=run(modes[label],tr);assert st==0
            exe=t/("trace-"+label);put(exe,elf)
            status,out=execute(exe,pack(*fail));words=list(struct.unpack("<"+"Q"*(len(out)//8),out)) if len(out)%8==0 else []
            x=(fail[1]*fail[2]+fail[3]*fail[4])&MAX;stride=(fail[2]+fail[4])&MAX
            expected=[v for k in range(64) for v in (1<<k,fs(fail[0],1<<k,stride,x)&1)]+[int.from_bytes(oracle(*fail),"little")]
            mismatches=[{"index":i,"actual":str(a),"expected":str(b)} for i,(a,b) in enumerate(zip(words,expected)) if a!=b]
            print("STC_S140_TRACE",json.dumps({"label":label,"status":status,"words":len(words),"mismatches":mismatches[:20],"last":str(words[-1]) if words else None}),flush=True)
        # Diagnostic success is NOT algorithm acceptance.
        print("STC_S140_DIAG_COMPLETE",json.dumps({"modes":len(results),"probes":len(probes),"all_pass":[k for k,v in results.items() if all(x["pass"] for x in v)],
            "source_exact_sha":os.environ["EXPECTED"],"production":False,"s139_accepted":False}),flush=True)
if __name__=="__main__":main()

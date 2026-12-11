"""S142: checked native u128/u64 quotient primitive, isolated IR admission and compatibility."""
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
        baseline=native
        fixednames=(LEX,P107,"emit_bootstrap_short_cmp_guard.stc")
        native=build(baseline,t/"s141-bootstrap",fixednames)
        native=build(native,t/"s141-native",fixednames)
        native=exact_rebuild(native,t/"s141-fixed",fixednames)
        native=exact_rebuild(native,t/"s141-fixed2",fixednames)
        # Opcode 44: (high, low, divisor) -> quotient. On zero or
        # high>=divisor reject with exit 75; native DIV never receives an
        # invalid dividend. The public parser does not yet expose this opcode.
        fixed=native
        names=(LEX,P107,"emit_bootstrap_checked_divwide.stc")
        native=build(fixed,t/"s142-bootstrap",names)
        native=build(native,t/"s142-native",names)
        native=exact_rebuild(native,t/"s142-fixed",names)
        native=exact_rebuild(native,t/"s142-fixed2",names)
        def program(ops):
            return pack(0,0,0,len(ops),*(v for pair in ops for v in pair))
        ir=program([(11,0),(11,0),(11,0),(44,0),(9,0),(1,0),(10,0)])
        status,elf=run(native/"emitter",ir);assert status==0
        opcode=bytes.fromhex("59585a4839ca720abf4b000000e9")
        assert elf.count(opcode)==1 and elf.count(bytes.fromhex("48f7f150"))==1
        exe=t/"quotient";put(exe,elf)
        # Validate emitted machine branch target, not only runtime result.
        at=elf.index(opcode);disp=struct.unpack_from("<i",elf,at+14)[0]
        target=at+18+disp
        assert target==len(elf)-192+108,(at,target,len(elf))
        rng=random.Random(0x142);checks=0;rejects=0
        for divisor in (1,2,3,7,31,256,1<<32,(1<<63)-1,1<<63,MAX-1,MAX):
            for high in sorted({0,divisor//2,divisor-1}):
                for low in (0,1,MAX//2,MAX-1,MAX):
                    want=((high<<64)|low)//divisor
                    assert execute(exe,pack(high,low,divisor))==("EXECUTED",pack(want)),(high,low,divisor)
                    checks+=1
            for high in sorted({divisor,MAX}):
                for low in (0,MAX):
                    assert execute(exe,pack(high,low,divisor))==("RUNTIME_EXIT_75",b""),(high,low,divisor)
                    rejects+=1
        for high in (0,1,MAX):
            assert execute(exe,pack(high,MAX,0))==("RUNTIME_EXIT_75",b"");rejects+=1
        for _ in range(512):
            divisor=rng.randrange(1,MAX+1);high=rng.randrange(divisor);low=rng.getrandbits(64)
            want=((high<<64)|low)//divisor
            assert execute(exe,pack(high,low,divisor))==("EXECUTED",pack(want));checks+=1
            high=rng.randrange(divisor,MAX+1)
            assert execute(exe,pack(high,low,divisor))==("RUNTIME_EXIT_75",b"");rejects+=1
        print("STC_S142_QUOTIENT_ACCEPT",json.dumps({"quotient_checks":checks,"runtime_rejects":rejects}),flush=True)
        # Preserve a live eval-stack value through DIV and recover the
        # remainder via modulo-2^64 arithmetic: lo - quotient*divisor.
        ir2=program([(11,0),(7,0),(11,0),(7,1),(11,0),(7,2),(1,0),(7,3),(1,0),(7,4),
                     (1,0x123456789abcdef0),(6,0),(6,1),(6,2),(44,0),(5,0),(8,4),
                     (6,0),(6,1),(6,2),(44,0),(8,3),
                     (6,3),(9,0),(6,1),(6,3),(6,2),(4,0),(3,0),(9,0),(6,4),(6,3),(5,0),(9,0),(1,0),(10,0)])
        st,elf2=run(native/"emitter",ir2);assert st==0
        pair=t/"quot-rem";put(pair,elf2)
        for _ in range(256):
            d=rng.randrange(1,MAX+1);h=rng.randrange(d);l=rng.getrandbits(64)
            q,r=divmod((h<<64)|l,d)
            assert execute(pair,pack(h,l,d))==("EXECUTED",pack(q,r,0x123456789abcdef0)),(h,l,d)
        invalid=[program([(11,0),(11,0),(44,0),(9,0),(1,0),(10,0)]),
                 program([(11,0),(11,0),(11,0),(44,1),(9,0),(1,0),(10,0)]),
                 program([(44,0),(9,0),(1,0),(10,0)]),
                 program([(11,0),(11,0),(11,0),(45,0),(9,0),(1,0),(10,0)])]
        for data in invalid:
            st,out=run(native/"emitter",data);assert st!=0 and not out
        # No new public syntax or default promotion. Exact unchanged codegen
        # on every classic and accepted optimized kernel source.
        for name in NAMES:
            raw=fixture(name).encode()
            assert compile_stc(native,raw)==compile_stc(fixed,raw),name
        for name in ("array_affine_sum.stc","array_affine_state.stc","gf2_adaptive_kernel.stc","xor_progression_floor.stc"):
            raw=source(name);assert compile_stc(native,raw)==compile_stc(fixed,raw),name
        print("STC_S142_ACCEPT",json.dumps({"quotient_checks":checks,"runtime_rejects":rejects,"quotient_remainder_sentinel":256,
            "invalid_ir":len(invalid),"unmarked_exact":134,"primitive_elf_sha256":digest(elf),"emitter_sha256":digest((native/"emitter").read_bytes()),
            "source_exact_sha":os.environ["EXPECTED"],"public_parser":False,"production":False}),flush=True)
if __name__=="__main__":main()

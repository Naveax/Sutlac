"""S163: repaired REX prefix, exact historical-byte correspondence and signed stride regression; exact S158 control."""
from test_stc_lea_muladd import *
import sys
import re
import ctypes
import hashlib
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

def preflight_opcode_pins():
    # Independent early audit, before any bootstrap execution. Keep literal
    # pins fixed and validate the test's AST, all three STC variants, and
    # external sha256sum against Python hashlib.
    import ast
    specifications=(
        ("S159","oldblock159","emit_bootstrap_xorprog_sse2fix",1064,
         "41db7ca3f245fe2ebadfb8a7b43d15969fda207f9e91949fb99990903dbd708d"),
        ("S160","block50","emit_bootstrap_xorprog_ssecompactfix",1008,
         "94b0bc25fc1f9565338ed318043fac41e7deb6b8cebb6e15f46f60fe86c480f8"))
    script=pathlib.Path(__file__).read_bytes()
    parsed=ast.parse(script)
    results=[]
    negative_checks=0
    all_ok=True
    with tempfile.TemporaryDirectory() as td:
        for label,var,stem,size,pin in specifications:
            matches=[node.value for node in ast.walk(parsed)
                     if isinstance(node,ast.Assign) and
                     any(isinstance(t,ast.Name) and t.id==var for t in node.targets)]
            assert len(matches)==1,(label,var,len(matches))
            call=matches[0]
            assert isinstance(call,ast.Call) and isinstance(call.func,ast.Attribute) and call.func.attr=="fromhex"
            expected=bytes.fromhex(ast.literal_eval(call.args[0]))
            # The corrected pin remains an external constant. Reject altered,
            # truncated, appended or substituted bytes, never learn a pin
            # from the candidate being tested.
            mutations=[]
            assert expected[0x5d:0x61]==bytes.fromhex("4d0fafc6")
            historical=bytearray(expected)
            historical[0x5d]=0x49
            historical=bytes(historical)
            historical_pin={"S159":"6d32d3e678994b5837393b7549b4072d37d0664fb1ecf9c7b3762ef0945ce241","S160":"e25af6a453a783d0637cd015b4bdfb4a5ca55a1dbd806ad84b51be6c6b947af3"}[label]
            assert hashlib.sha256(historical).hexdigest()==historical_pin
            for suffix in ("","_pipe","_clock"):
                previous=(ROOT/(stem.removesuffix("fix")+suffix+".stc")).read_bytes()
                words=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",previous)
                assert len(words)==1
                previous_block=b"".join(int(line.split()[1]).to_bytes(8,"little") for line in words[0].splitlines())
                assert previous_block==historical,(label,suffix)
            print("STC_S163_HISTORICAL_REX",json.dumps({"candidate":label,"offset":93,"old":73,"new":77,"old_sha256":historical_pin,"new_sha256":pin,"source_variants":3}),flush=True)
            for offset in (0,len(expected)//2,len(expected)-1):
                for bit in range(8):
                    altered=bytearray(expected)
                    altered[offset]^=1<<bit
                    mutations.append(bytes(altered))
            mutations.extend((expected[:-1],expected+b"\x00"))
            assert all(hashlib.sha256(m).hexdigest()!=pin for m in mutations)
            negative_checks+=len(mutations)
            for suffix in ("_fixture","","_pipe","_clock"):
                if suffix=="_fixture":
                    blob=expected
                    source_sha=hashlib.sha256(script).hexdigest()
                else:
                    source_data=(ROOT/(stem+suffix+".stc")).read_bytes()
                    source_sha=hashlib.sha256(source_data).hexdigest()
                    words=re.findall(rb"if op==50\n((?:write64 [0-9]+\n)+)end",source_data)
                    assert len(words)==1,(label,suffix,len(words))
                    blob=b"".join(int(line.split()[1]).to_bytes(8,"little") for line in words[0].splitlines())
                file=pathlib.Path(td)/"opcode.bin"
                file.write_bytes(blob)
                sha=hashlib.sha256(blob).hexdigest()
                external=subprocess.check_output(["sha256sum",str(file)],text=True).split()[0]
                ok=(len(blob)==size and sha==external==pin and blob==expected)
                record={"candidate":label,"source":suffix,"source_sha256":source_sha,
                        "length":len(blob),"expected_length":size,"python_sha256":sha,
                        "external_sha256":external,"pinned_sha256":pin,
                        "fixture_equal":blob==expected,"pass":ok}
                if not ok:
                    record["actual_hex"]=blob.hex()
                print("STC_S163_PIN_PREFLIGHT",json.dumps(record),flush=True)
                results.append(record)
                all_ok=all_ok and ok
    print("STC_S163_PREFLIGHT_RESULT",json.dumps({"checks":len(results),"passed":sum(r["pass"] for r in results),"mutation_rejects":negative_checks}),flush=True)
    assert all_ok,results

def main():
    preflight_opcode_pins()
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
        software=native
        names=(LEX,P107,"emit_bootstrap_checked_divwide.stc")
        native=build(software,t/"wide-bootstrap",names)
        native=build(native,t/"wide-native",names)
        native=exact_rebuild(native,t/"wide-fixed",names)
        native=exact_rebuild(native,t/"wide-fixed2",names)
        # Exact software IR is independently parsed from readable STC.
        # Replace only its restoring-division block; no other source is
        # recognized and no benchmark-specific input values enter lowering.
        def lower(raw):
            v=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            assert v[:4]==[0,0,0,359]
            ops=[tuple(v[i:i+2]) for i in range(4,len(v),2)]
            assert ops[270:331]==[tuple(x) for x in [[1,0],[8,23],[1,64],[8,24],[6,16],[1,0],[13,0],[15,295],[6,15],[1,72057594037927936],[12,0],[15,295],[6,24],[1,8],[12,0],[15,287],[16,295],[6,15],[25,8],[8,15],[6,24],[1,8],[3,0],[8,24],[16,278],[1,0],[6,24],[12,0],[15,331],[6,16],[6,16],[2,0],[6,15],[26,63],[2,0],[8,16],[6,15],[25,1],[8,15],[6,23],[6,23],[2,0],[8,23],[6,16],[6,10],[12,0],[15,318],[16,326],[6,16],[6,10],[3,0],[8,16],[6,23],[1,1],[2,0],[8,23],[6,24],[1,1],[3,0],[8,24],[16,295]]]
            replacement=[(6,16),(6,15),(6,10),(44,0),(8,23),(6,15),(6,23),(6,10),(4,0),(3,0),(8,16)]
            out=[]
            for i,(op,arg) in enumerate(ops):
                if i==270:out+=replacement
                if 270<=i<331:continue
                if op in (15,16):
                    assert not 270<arg<331
                    if arg>=331:arg-=50
                out.append((op,arg))
            return pack(0,0,0,len(out),*(x for pair in out for x in pair))
        division=native
        names=(LEX,P107,"emit_bootstrap_mulhi.stc")
        native=build(division,t/"mul-bootstrap",names)
        native=build(native,t/"mul-native",names)
        native=exact_rebuild(native,t/"mul-fixed",names)
        native=exact_rebuild(native,t/"mul-fixed2",names)
        def lower_mul(raw):
            v=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            assert v[:4]==[0,0,0,309]
            ops=[tuple(v[i:i+2]) for i in range(4,len(v),2)]
            assert ops[193:247]==[tuple(x) for x in [[6,11],[1,4294967296],[24,0],[8,17],[6,11],[26,32],[8,18],[6,9],[1,4294967296],[24,0],[8,19],[6,9],[26,32],[8,20],[6,17],[6,19],[4,0],[8,22],[6,22],[1,4294967296],[24,0],[8,15],[6,18],[6,19],[4,0],[6,22],[26,32],[2,0],[8,22],[6,22],[26,32],[8,21],[6,17],[6,20],[4,0],[6,22],[1,4294967296],[24,0],[2,0],[8,22],[6,18],[6,20],[4,0],[6,21],[2,0],[6,22],[26,32],[2,0],[8,16],[6,22],[25,32],[6,15],[2,0],[8,15]]]
            replacement=[(6,11),(6,9),(45,0),(8,16),(6,11),(6,9),(4,0),(8,15)]
            out=[]
            for i,(op,arg) in enumerate(ops):
                if i==193:out+=replacement
                if 193<=i<247:continue
                if op in (15,16):
                    assert not 193<arg<247
                    if arg>=247:arg-=46
                out.append((op,arg))
            return pack(0,0,0,len(out),*(x for pair in out for x in pair))
        def lower_period(raw):
            v=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            assert v[:4]==[0,0,0,263]
            ops=[tuple(v[i:i+2]) for i in range(4,len(v),2)]
            assert ops[119:193]==[tuple(x) for x in [[6,11],[6,10],[12,0],[15,124],[16,157],[6,11],[6,10],[24,0],[8,14],[6,10],[1,9223372036854775808],[13,0],[15,140],[6,13],[6,9],[26,1],[1,2],[24,0],[5,0],[8,13],[16,155],[6,11],[6,10],[6,10],[2,0],[24,0],[6,14],[14,0],[15,155],[6,13],[6,9],[26,1],[1,2],[24,0],[5,0],[8,13],[6,14],[8,11],[6,12],[6,10],[12,0],[15,162],[16,193],[6,12],[6,10],[24,0],[8,14],[6,10],[1,9223372036854775808],[13,0],[15,177],[6,13],[6,9],[1,2],[24,0],[5,0],[8,13],[16,191],[6,12],[6,10],[6,10],[2,0],[24,0],[6,14],[14,0],[15,191],[6,13],[6,9],[1,2],[24,0],[5,0],[8,13],[6,14],[8,12]]]
            pre=[tuple(x) for x in [[6,6],[8,22],[6,22],[1,2],[24,0],[1,0],[13,0],[15,16],[6,8],[6,8],[2,0],[8,8],[6,22],[26,1],[8,22],[16,2],[6,0],[1,2],[24,0],[1,1],[13,0],[15,27],[6,5],[6,8],[24,0],[8,7],[16,51],[6,0],[1,4],[24,0],[1,2],[13,0],[15,35],[6,8],[8,7],[6,0],[8,22],[6,22],[1,2],[24,0],[1,0],[13,0],[15,51],[6,8],[6,8],[2,0],[8,8],[6,22],[26,1],[8,22],[16,37]]]
            norm=[tuple(x) for x in [[6,11],[6,10],[12,0],[15,5],[16,27],[1,0],[6,11],[6,10],[44,0],[8,23],[6,11],[6,23],[6,10],[4,0],[3,0],[8,11],[6,13],[6,23],[1,2],[24,0],[6,9],[26,1],[1,2],[24,0],[4,0],[5,0],[8,13],[6,12],[6,10],[12,0],[15,32],[16,53],[1,0],[6,12],[6,10],[44,0],[8,23],[6,12],[6,23],[6,10],[4,0],[3,0],[8,12],[6,13],[6,23],[1,2],[24,0],[6,9],[1,2],[24,0],[4,0],[5,0],[8,13]]]
            shift=len(pre);delta=len(norm)-74
            def remap(j):
                if j<101:return j
                if j<=119:return j+shift
                assert j>=193
                return j+shift+delta
            out=[]
            for i,(op,arg) in enumerate(ops):
                if i==101:out.extend((o,a+101 if o in (15,16) else a) for o,a in pre)
                if i==119:out.extend((o,a+119+shift if o in (15,16) else a) for o,a in norm)
                if 119<=i<193:continue
                if op in (15,16):arg=remap(arg)
                out.append((op,arg))
            return pack(0,0,0,len(out),*(x for pair in out for x in pair))
        period=native
        names=(LEX,P107,"emit_bootstrap_and.stc")
        native=build(period,t/"and-bootstrap",names)
        native=build(native,t/"and-native",names)
        native=exact_rebuild(native,t/"and-fixed",names)
        native=exact_rebuild(native,t/"and-fixed2",names)
        def ir_program(ops):
            return pack(0,0,0,len(ops),*(v for pair in ops for v in pair))
        st,ae=run(native/"emitter",ir_program([(11,0),(11,0),(46,0),(9,0),(1,0),(10,0)]));assert st==0
        assert ae.count(bytes.fromhex("59584821c8509090"))==1
        and_exe=t/"and-primitive";put(and_exe,ae)
        and_rng=random.Random(0x147);and_checks=0
        for a,b in [(a,b) for a in (0,1,2,255,1<<32,1<<63,MAX) for b in (0,1,2,255,1<<32,1<<63,MAX)]+[(and_rng.getrandbits(64),and_rng.getrandbits(64)) for _ in range(512)]:
            assert execute(and_exe,pack(a,b))==("EXECUTED",pack(a&b));and_checks+=1
        for invalid in ([(46,0),(9,0),(1,0),(10,0)],[(11,0),(46,0),(9,0),(1,0),(10,0)],[(11,0),(11,0),(46,1),(9,0),(1,0),(10,0)],[(11,0),(11,0),(47,0),(9,0),(1,0),(10,0)]):
            st,out=run(native/"emitter",ir_program(invalid));assert st!=0 and not out
        print("STC_S163_AND_ACCEPT",json.dumps({"checks":and_checks,"invalid_ir":4,"emitter_sha256":digest((native/"emitter").read_bytes())}),flush=True)
        def lower_mask(raw):
            v=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            assert v[:4]==[0,0,0,293]
            ops=[tuple(v[i:i+2]) for i in range(4,len(v),2)]
            assert ops[101:152]==[tuple(x) for x in [[6,6],[8,22],[6,22],[1,2],[24,0],[1,0],[13,0],[15,117],[6,8],[6,8],[2,0],[8,8],[6,22],[26,1],[8,22],[16,103],[6,0],[1,2],[24,0],[1,1],[13,0],[15,128],[6,5],[6,8],[24,0],[8,7],[16,152],[6,0],[1,4],[24,0],[1,2],[13,0],[15,136],[6,8],[8,7],[6,0],[8,22],[6,22],[1,2],[24,0],[1,0],[13,0],[15,152],[6,8],[6,8],[2,0],[8,8],[6,22],[26,1],[8,22],[16,138]]]
            assert ops[156:166]==[tuple(x) for x in [[6,0],[8,9],[6,8],[8,10],[6,6],[8,11],[6,5],[8,12],[1,0],[8,13]]]
            pre=[tuple(x) for x in [[1,9223372036854775808],[6,6],[12,0],[15,16],[6,5],[6,0],[1,1],[3,0],[6,6],[4,0],[2,0],[8,5],[1,0],[6,6],[3,0],[8,6],[6,6],[1,0],[6,6],[3,0],[46,0],[8,8],[6,0],[1,1],[46,0],[1,1],[13,0],[15,35],[6,5],[6,8],[1,1],[3,0],[46,0],[8,7],[16,51],[6,0],[1,2],[46,0],[1,2],[13,0],[15,43],[6,8],[8,7],[6,8],[6,0],[1,0],[6,0],[3,0],[46,0],[4,0],[8,8]]]
            init=[tuple(x) for x in [[6,0],[8,9],[6,8],[8,10],[6,8],[1,1],[3,0],[8,14],[6,6],[6,14],[46,0],[8,11],[6,5],[6,14],[46,0],[8,12],[1,0],[8,13],[1,0],[6,6],[6,8],[46,0],[12,0],[15,29],[6,9],[26,1],[1,1],[46,0],[8,13],[1,0],[6,5],[6,8],[46,0],[12,0],[15,41],[6,13],[6,9],[1,1],[46,0],[5,0],[8,13]]]
            d1=len(pre)-51;d2=len(init)+1-10
            def remap(j):
                if j<=101:return j
                assert j>=152
                if j<=156:return j+d1
                assert j>=166
                return j+d1+d2
            out=[]
            for i,(op,arg) in enumerate(ops):
                if i==101:out.extend((o,a+101 if o in (15,16) else a) for o,a in pre)
                if i==156:
                    out.extend((o,a+156+d1 if o in (15,16) else a) for o,a in init)
                    out.append((16,remap(223)))
                if 101<=i<152 or 156<=i<166:continue
                if op in (15,16):arg=remap(arg)
                out.append((op,arg))
            return pack(0,0,0,len(out),*(x for pair in out for x in pair))
        masked=native
        names=(LEX,P107,"emit_bootstrap_divrem.stc")
        native=build(masked,t/"divrem-bootstrap",names)
        native=build(native,t/"divrem-native",names)
        native=exact_rebuild(native,t/"divrem-fixed",names)
        native=exact_rebuild(native,t/"divrem-fixed2",names)
        # Both opcodes produce one quotient stack result and write a declared
        # remainder local. Force stack and register destinations by varying use.
        dr_rng=random.Random(0x148);checks=rejects=invalids=0
        for op,depth in ((47,4),(48,3)):
            for hot in (False,True):
                declarations=[pair for i in range(depth) for pair in ((11,0),(7,i))]
                declarations.extend(((1,0),(7,depth),(1,0),(7,depth+1)))
                extra=[]
                if hot:
                    for _ in range(12):extra.extend(((6,depth),(1,0),(2,0),(8,depth)))
                calc=[(6,i) for i in range(depth)]+[(op,depth),(8,depth+1)]
                tail=[(6,depth+1),(9,0),(6,depth),(9,0),(1,0),(10,0)]
                st,elf=run(native/"emitter",ir_program(declarations+extra+calc+tail));assert st==0
                marker=bytes.fromhex("595e585f48f7e74801f04883d2004839ca720abf4b000000e9" if op==47 else "59585a4839ca720abf4b000000e9")
                at=elf.index(marker);disp=struct.unpack_from("<i",elf,at+len(marker))[0]
                assert at+len(marker)+4+disp==len(elf)-192+108
                exe=t/("divrem-"+str(op)+"-"+str(hot));put(exe,elf)
                vals=(0,1,2,255,1<<32,1<<63,MAX)
                cases=[]
                if op==47:
                    for a in vals:
                        for n in vals:
                            for m in vals:cases.append((a,n,MAX-a,m))
                    cases.extend(tuple(dr_rng.getrandbits(64) for _ in range(4)) for _ in range(256))
                else:
                    for h in vals:
                        for l in vals:
                            for m in vals:cases.append((h,l,m))
                    cases.extend(tuple(dr_rng.getrandbits(64) for _ in range(3)) for _ in range(256))
                for data in cases:
                    num=data[0]*data[1]+data[2] if op==47 else (data[0]<<64)|data[1]
                    den=data[-1]
                    if den==0 or num//den>MAX:
                        assert execute(exe,pack(*data))==("RUNTIME_EXIT_75",b""),(op,data);rejects+=1
                    else:
                        q,r=divmod(num,den)
                        assert execute(exe,pack(*data))==("EXECUTED",pack(q,r)),(op,data);checks+=1
                for bad in ([(6,i) for i in range(depth)]+[(op,64),(8,depth+1)],[(6,i) for i in range(depth-1)]+[(op,depth),(8,depth+1)]):
                    st,out=run(native/"emitter",ir_program(declarations+bad+tail));assert st!=0 and not out;invalids+=1
        print("STC_S163_DIVREM_ACCEPT",json.dumps({"checks":checks,"runtime_rejects":rejects,"invalid_ir":invalids,"emitter_sha256":digest((native/"emitter").read_bytes())}),flush=True)
        def lower_divrem(raw):
            v=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            assert v[:4]==[0,0,0,325]
            ops=[tuple(v[i:i+2]) for i in range(4,len(v),2)]
            edits=[(207,218,[tuple(v) for v in [[1,0],[6,11],[6,10],[48,11],[8,23]]],[tuple(v) for v in [[1,0],[6,11],[6,10],[44,0],[8,23],[6,11],[6,23],[6,10],[4,0],[3,0],[8,11]]]),(234,245,[tuple(v) for v in [[1,0],[6,12],[6,10],[48,12],[8,23]]],[tuple(v) for v in [[1,0],[6,12],[6,10],[44,0],[8,23],[6,12],[6,23],[6,10],[4,0],[3,0],[8,12]]]),(255,301,[tuple(v) for v in [[6,11],[6,9],[6,12],[6,10],[47,12],[8,23],[6,23],[1,0],[13,0],[15,-11],[16,308],[6,23],[8,9]]],[tuple(v) for v in [[6,11],[6,9],[45,0],[8,16],[6,11],[6,9],[4,0],[8,15],[6,15],[6,12],[2,0],[8,22],[6,22],[6,15],[12,0],[15,275],[6,16],[1,1],[2,0],[8,16],[6,22],[8,15],[6,16],[1,0],[13,0],[15,286],[6,15],[6,10],[12,0],[15,286],[16,308],[6,16],[6,15],[6,10],[44,0],[8,23],[6,15],[6,23],[6,10],[4,0],[3,0],[8,16],[6,23],[8,9],[6,16],[8,12]]])]
            for lo,hi,repl,guarded in edits:assert ops[lo:hi]==guarded
            def remap(j):
                d=0
                for lo,hi,repl,_ in edits:
                    if j<=lo:return j+d
                    assert j>=hi
                    d+=len(repl)-(hi-lo)
                return j+d
            out=[];i=0
            while i<len(ops):
                edit=next((x for x in edits if x[0]==i),None)
                if edit:
                    lo,hi,repl,_=edit;off=len(out)
                    for op,arg in repl:
                        if op in (15,16):arg=off-arg if arg<0 else remap(arg)
                        out.append((op,arg))
                    i=hi
                else:
                    op,arg=ops[i]
                    if op in (15,16):arg=remap(arg)
                    out.append((op,arg));i+=1
            return pack(0,0,0,len(out),*(v for pair in out for v in pair))
        divrem=native
        names=(LEX,P107,"emit_bootstrap_floorparity.stc")
        native=build(divrem,t/"floorparity-bootstrap",names)
        native=build(native,t/"floorparity-native",names)
        native=exact_rebuild(native,t/"floorparity-fixed",names)
        native=exact_rebuild(native,t/"floorparity-fixed2",names)
        def parity_oracle(n,m,a,b):
            p=0
            while True:
                q,a=divmod(a,m);p+=n*(n-1)//2*q
                q,b=divmod(b,m);p+=n*q
                y=a*n+b
                if y<m:return p&1
                n,b=divmod(y,m);m,a=a,m
        direct=[(11,0)]*4+[(49,0),(9,0),(1,0),(10,0)]
        st,pe=run(native/"emitter",ir_program(direct));assert st==0
        marker=bytes.fromhex("595f5e584885f6750abf4b000000e9")
        at=pe.index(marker);disp=struct.unpack_from("<i",pe,at+15)[0]
        assert at+19+disp==len(pe)-192+108
        expected=bytes.fromhex("595f5e584885f6750abf4b000000e90000000041504151415241534989c04989f14989fa4989cb31f64d39ca72154c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72104c89d831d249f7f14989d34421c031c64c89d049f7e04c01d84883d2004885d275054c39c8720e49f7f14989c04989d34d87d1ebac89f083e001415b415a41594158500f1f440000")
        assert pe[at:at+15]==expected[:15] and pe[at+19:at+144]==expected[19:]
        exe=t/"floorparity";put(exe,pe)
        # Four live locals plus a live eval-stack sentinel must survive.
        dec=[pair for i in range(8) for pair in ((11,0),(7,i))]
        dec.extend(((1,0),(7,8)))
        hot=[]
        for i in range(4,8):
            for _ in range(12):hot.extend(((6,i),(1,0),(2,0),(8,i)))
        live=dec+hot+[(1,0x0123456789abcdef)]+[(6,i) for i in range(4)]+[(49,0),(5,0),(8,8)]
        for i in (8,4,5,6,7):live.extend(((6,i),(9,0)))
        live.extend(((1,0),(10,0)))
        st,live_elf=run(native/"emitter",ir_program(live));assert st==0
        live_exe=t/"floorparity-live";put(live_exe,live_elf)
        rng49=random.Random(0x149);checks49=0
        vals49=(0,1,2,3,255,1<<32,1<<63,MAX)
        cases49=[(n,m,a,b) for n in vals49 for m in vals49[1:] for a in vals49 for b in vals49]
        cases49.extend((rng49.getrandbits(64),rng49.getrandbits(64) or 1,rng49.getrandbits(64),rng49.getrandbits(64)) for _ in range(1024))
        for row in cases49:
            want=parity_oracle(*row)
            assert execute(exe,pack(*row))==("EXECUTED",pack(want)),row
            keep=tuple(rng49.getrandbits(64) for _ in range(4))
            assert execute(live_exe,pack(*row,*keep))==("EXECUTED",pack(want^0x0123456789abcdef,*keep)),row
            checks49+=1
        for n in vals49:
            assert execute(exe,pack(n,0,MAX,MAX))==("RUNTIME_EXIT_75",b"")
        invalid49=[[(11,0)]*3+[(49,0),(9,0),(1,0),(10,0)],[(11,0)]*4+[(49,1),(9,0),(1,0),(10,0)],[(11,0)]*4+[(50,0),(9,0),(1,0),(10,0)]]
        for row in invalid49:
            st,out=run(native/"emitter",ir_program(row));assert st!=0 and not out
        print("STC_S163_FLOORPARITY_ACCEPT",json.dumps({"oracle":checks49,"live_homes_and_stack":checks49,"zero_modulus":len(vals49),"invalid_ir":len(invalid49),"emitter_sha256":digest((native/"emitter").read_bytes()),"primitive_sha256":digest(pe)}),flush=True)
        def lower_floorparity(raw):
            v=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            assert v[:4]==[0,0,0,280]
            ops=[tuple(v[i:i+2]) for i in range(4,len(v),2)]
            assert ops[197:263]==[tuple(x) for x in [[16,243],[1,1],[1,1],[13,0],[15,263],[6,11],[6,10],[12,0],[15,207],[16,223],[1,0],[6,11],[6,10],[48,11],[8,23],[6,13],[6,23],[1,2],[24,0],[6,9],[26,1],[1,2],[24,0],[4,0],[5,0],[8,13],[6,12],[6,10],[12,0],[15,228],[16,243],[1,0],[6,12],[6,10],[48,12],[8,23],[6,13],[6,23],[1,2],[24,0],[6,9],[1,2],[24,0],[4,0],[5,0],[8,13],[6,11],[6,9],[6,12],[6,10],[47,12],[8,23],[6,23],[1,0],[13,0],[15,254],[16,263],[6,23],[8,9],[6,10],[8,22],[6,11],[8,10],[6,22],[8,11],[16,198]]]
            repl=[tuple(x) for x in [[6,9],[6,10],[6,11],[6,12],[49,0],[6,13],[5,0],[8,13]]]
            out=[]
            for i,(op,arg) in enumerate(ops):
                if i==197:out+=repl
                if 197<=i<263:continue
                if op in (15,16):
                    assert not 197<arg<263
                    if arg>=263:arg-=58
                out.append((op,arg))
            return pack(0,0,0,len(out),*(v for pair in out for v in pair))
        regparity=native
        names=(LEX,P107,"emit_bootstrap_xorprog.stc")
        native=build(regparity,t/"xorprog-bootstrap",names)
        native=build(native,t/"xorprog-native",names)
        native=exact_rebuild(native,t/"xorprog-fixed",names)
        native=exact_rebuild(native,t/"xorprog-fixed2",names)
        s150=native
        assert digest((s150/"emitter").read_bytes())=="fb7ef4d97829b9c4307eec9372105dcca5c051807d4d3fbbfb74801a227d2f2b"
        names=(LEX,P107,"emit_bootstrap_xorprog_prefix.stc")
        native=build(s150,t/"prefix-bootstrap",names)
        native=build(native,t/"prefix-native",names)
        native=exact_rebuild(native,t/"prefix-fixed",names)
        native=exact_rebuild(native,t/"prefix-fixed2",names)
        s152=native
        assert digest((s152/"emitter").read_bytes())=="bf14d37b354ab255a4532bf06fab743c20662a9578fb0074a799bf2ab5e96f1f"
        names=(LEX,P107,"emit_bootstrap_xorprog_pow2.stc")
        native=build(s152,t/"pow2-bootstrap",names)
        native=build(native,t/"pow2-native",names)
        native=exact_rebuild(native,t/"pow2-fixed",names)
        native=exact_rebuild(native,t/"pow2-fixed2",names)
        s153=native
        assert digest((s153/"emitter").read_bytes())=="f9cc3ccea2a971979073966a33e6dd5cef38d894ffc27add6d3a1df9a54ba672"
        names=(LEX,P107,"emit_bootstrap_xorprog_reflect.stc")
        native=build(s153,t/"reflect-bootstrap",names)
        native=build(native,t/"reflect-native",names)
        native=exact_rebuild(native,t/"reflect-fixed",names)
        native=exact_rebuild(native,t/"reflect-fixed2",names)
        s155=native
        assert digest((s155/"emitter").read_bytes())=="5404380128ba876d3edf9591db61fa6850c1e7861b13e5ac2ed5f73bdd385e5e"
        names=(LEX,P107,"emit_bootstrap_xorprog_firstshift.stc")
        native=build(s155,t/"firstshift-bootstrap",names)
        native=build(native,t/"firstshift-native",names)
        native=exact_rebuild(native,t/"firstshift-fixed",names)
        native=exact_rebuild(native,t/"firstshift-fixed2",names)
        s157=native
        assert digest((s157/"emitter").read_bytes())=="2c62f0a0d3106dcc70f34133ac2b95beb2c5be909075f463662ca03a3ff8bf5a"
        names=(LEX,P107,"emit_bootstrap_xorprog_quad.stc")
        native=build(s157,t/"quad-bootstrap",names)
        native=build(native,t/"quad-native",names)
        native=exact_rebuild(native,t/"quad-fixed",names)
        native=exact_rebuild(native,t/"quad-fixed2",names)
        s158=native
        assert digest((s158/"emitter").read_bytes())=="4a59a18eaa27f4cdde71ce3117b81b3838fccc7207c815adfdbff3735b03c6eb"
        # Reproduce S159 for byte diagnostics, not a performance promotion.
        names=(LEX,P107,"emit_bootstrap_xorprog_sse2fix.stc")
        failed159=build(s158,t/"s159-diagnostic-bootstrap",names)
        failed159=build(failed159,t/"s159-diagnostic-native",names)
        failed159=exact_rebuild(failed159,t/"s159-diagnostic-fixed",names)
        failed159=exact_rebuild(failed159,t/"s159-diagnostic-fixed2",names)
        names=(LEX,P107,"emit_bootstrap_xorprog_ssecompactfix.stc")
        native=build(s158,t/"ssecompact-bootstrap",names)
        native=build(native,t/"ssecompact-native",names)
        native=exact_rebuild(native,t/"ssecompact-fixed",names)
        native=exact_rebuild(native,t/"ssecompact-fixed2",names)
        def prog_oracle(n,x,stride):
            return sum(parity_oracle(n,1<<i,stride,x)<<i for i in range(64))
        direct50=[(11,0)]*3+[(50,0),(9,0),(1,0),(10,0)]
        st,pe50=run(native/"emitter",ir_program(direct50));assert st==0
        block50=bytes.fromhex("59585a53415041514152415341544155415641574989d44989c54989ce31db4d85e40f84ae0300004d85f6750d41f6c401490f45dde99c0300004c89f04c89f248f7da4d85f6480f48c2488d50ff4885d075704c39f0740c4d8d4424ff4d0fafc64d01c541f6c401490f45dd4821d3480fbcc84d89e849d3e84f8d4c20ff49ffc84d89ca49d1ea4183e2014f8d1c114183f20141f6c1014d0f45da4d89c249d1ea4183e2014f8d0c104183f20141f6c0014d0f45ca4d31cb49d3e34c31dbe9130300004981fc000100000f83990000004983fc0c727f4983fc300f83540200004c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f84a10200004c31eb83f9010f84950200004c31c383f9020f84890200004831d3e9810200004c31eb4d01f549ffcc0f856cffffffe96d0200004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f84df0100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9980000004983f80175184d39cb0f82df0000004c89d831d249f7f131c6e9d00000004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275054c39c8726d49f7f14989c04989d34c89cf4d89d14989fae968ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae912ffffff40f6c60174034c31fb4d01ff4985cf0f85c8feffffe9a20000004883ec30f30f7f0424f30f7f4c2410f30f7f5424204c89e183e10749c1ec034f8d4435004f8d0c3666490f6ec566490f6ec8660f6cc166490f6ec9660f6cc9660fefd2660fefd0660fd4c1660fefd0660fd4c1660fefd0660fd4c1660fefd0660fd4c149ffcc75db66490f7ec5660f6fc2660f73d808660fefd066480f7ed3f30f6f0424f30f6f4c2410f30f6f5424204883c43085c9740a4c31eb4d01f5ffc975f64889d8415f415e415d415c415b415a415941585b50900f1f4000")
        def byte_receipt(label,emitted,expected):
            anchors=[m.start() for m in re.finditer(re.escape(expected[:16]),emitted)]
            details=[]
            for at in anchors:
                got=emitted[at:at+len(expected)]
                diffs=[i for i,(a,b) in enumerate(zip(got,expected)) if a!=b]
                details.append({"offset":at,"actual_bytes":len(got),"actual_sha256":digest(got),
                    "first_different_offsets":diffs[:32],"difference_count":len(diffs),
                    "actual_hex":got.hex() if got!=expected else None})
            result={"label":label,"elf_bytes":len(emitted),"elf_sha256":digest(emitted),
                    "header_sizes":list(struct.unpack_from("<QQ",emitted,96)) if len(emitted)>=112 else None,
                    "expected_bytes":len(expected),"expected_sha256":digest(expected),
                    "exact_count":emitted.count(expected),"anchors":details}
            print("STC_S163_BYTE_RECEIPT",json.dumps(result),flush=True)
            return result
        oldblock159=bytes.fromhex("59585a53415041514152415341544155415641574989d44989c54989ce31db4d85e40f84e80300004d85f6750d41f6c401490f45dde9d60300004c89f04c89f248f7da4d85f6480f48c2488d50ff4885d075704c39f0740c4d8d4424ff4d0fafc64d01c541f6c401490f45dd4821d3480fbcc84d89e849d3e84f8d4c20ff49ffc84d89ca49d1ea4183e2014f8d1c114183f20141f6c1014d0f45da4d89c249d1ea4183e2014f8d0c104183f20141f6c0014d0f45ca4d31cb49d3e34c31dbe94d0300004981fc000100000f83990000004983fc0c727f4983fc300f83540200004c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f84db0200004c31eb83f9010f84cf0200004c31c383f9020f84c30200004831d3e9bb0200004c31eb4d01f549ffcc0f856cffffffe9a70200004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f84190200004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9980000004983f80175184d39cb0f82df0000004c89d831d249f7f131c6e9d00000004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275054c39c8726d49f7f14989c04989d34c89cf4d89d14989fae968ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae912ffffff40f6c60174034c31fb4d01ff4985cf0f85c8feffffe9dc0000004883ec50f30f7f0424f30f7f4c2410f30f7f542420f30f7f5c2430f30f7f6424404c89e183e10749c1ec034f8d4435004f8d0c364b8d540d004b8d3c084d01c966490f6ec566490f6ec8660f6cc166480f6eca66480f6ed7660f6cca66490f6ed1660f6cd2660fefdb660fefe4660fefd8660fefe1660fd4c2660fd4ca660fefd8660fefe1660fd4c2660fd4ca49ffcc75db660fefdc660f6fe3660f73dc08660fefdc66480f7edb66490f7ec5f30f6f0424f30f6f4c2410f30f6f542420f30f6f5c2430f30f6f6424404883c45085c9740a4c31eb4d01f5ffc975f64889d8415f415e415d415c415b415a415941585b50906690")
        status159,out159=run(failed159/"emitter",ir_program(direct50))
        print("STC_S163_S159_DIAGNOSTIC",json.dumps({"status":status159,"emitter_sha256":digest((failed159/"emitter").read_bytes())}),flush=True)
        receipt159=byte_receipt("S159 repaired candidate",out159,oldblock159)
        receipt160=byte_receipt("S160 repaired compact candidate",pe50,block50)
        print("STC_S163_POSTBOOT_PINS",json.dumps({"s159_sha256":hashlib.sha256(oldblock159).hexdigest(),"s160_sha256":hashlib.sha256(block50).hexdigest(),"s159_digest_helper":digest(oldblock159),"s160_digest_helper":digest(block50)}),flush=True)
        assert digest(oldblock159)==hashlib.sha256(oldblock159).hexdigest()=="41db7ca3f245fe2ebadfb8a7b43d15969fda207f9e91949fb99990903dbd708d"
        assert digest(block50)==hashlib.sha256(block50).hexdigest()=="94b0bc25fc1f9565338ed318043fac41e7deb6b8cebb6e15f46f60fe86c480f8"
        for suffix in ("","_pipe","_clock"):
            rawsource=(ROOT/("emit_bootstrap_xorprog_ssecompactfix"+suffix+".stc")).read_text()
            words=re.search(r"if op==50\n((?:write64 [0-9]+\n)+)end",rawsource)
            assert words is not None
            decoded=b"".join(int(line.split()[1]).to_bytes(8,"little") for line in words.group(1).splitlines())
            assert decoded==block50,suffix
        assert status159==0 and receipt159["exact_count"]==1 and receipt159["header_sizes"]==[len(out159),len(out159)],receipt159
        assert receipt160["exact_count"]==1 and receipt160["header_sizes"]==[len(pe50),len(pe50)],receipt160
        # Scoped S159 revalidation; old failure is retained and this is not
        # full S159 acceptance. Exercise both scalar and SIMD boundaries.
        oldexe=t/"s159-revalidated"
        put(oldexe,out159)
        repaired_exe=t/"s160-rex-witness"
        put(repaired_exe,pe50)
        witness=(1,2,MAX-1)
        for tag,exe in (("S159",oldexe),("S160",repaired_exe)):
            assert execute(exe,pack(*witness))==("EXECUTED",pack(2)),tag
            checks=0
            for k in range(64):
                for n in (0,1,2,3,7,12,47,48,127,255,256,257,MAX):
                    for x in (0,1,2,3,(1<<k)-1,1<<k,MAX):
                        row=(n,x,(-(1<<k))&MAX)
                        want=prog_oracle(*row)
                        assert execute(exe,pack(*row))==("EXECUTED",pack(want)),(tag,row,want)
                        checks+=1
            print("STC_S163_SIGNED_REX_ACCEPT",json.dumps({"candidate":tag,"checks":checks,"witness":list(witness),"expected":2}),flush=True)
        oldrng=random.Random(162)
        oldchecks=0
        for n in range(260):
            for _ in range(4):
                x=oldrng.getrandbits(64)
                a=oldrng.getrandbits(64)
                want=0
                for i in range(n):
                    want^=(x+i*a)&MAX
                assert want==prog_oracle(n,x,a)
                assert execute(oldexe,pack(n,x,a))==("EXECUTED",pack(want)),(n,x,a)
                oldchecks+=1
        print("STC_S163_S159_SCOPED_REVALIDATION",json.dumps({"checks":oldchecks,"full_acceptance":False}),flush=True)
        # Independent test-only assembly harness consumes actual emitted bytes.
        pos=pe50.index(block50)
        (t/"s160-emitted.bin").write_bytes(pe50[pos:pos+len(block50)])
        abi_lib=t/"s160-simd-abi.so"
        subprocess.run([os.environ.get("CC","cc"),"-shared","-fPIC",str(ROOT/"test_xorprog_simd_abi.S"),"-o",str(abi_lib)],cwd=t,check=True,timeout=30)
        check=ctypes.CDLL(str(abi_lib)).check
        check.argtypes=[ctypes.c_uint64]*3
        check.restype=ctypes.c_int
        ar=random.Random(160)
        for i in range(4096):
            n=ar.randrange(48,256) if i<2048 else ar.getrandbits(64)
            x=ar.getrandbits(64)
            a=ar.getrandbits(64)|3
            assert check(n,x,a)==1,(n,x,a)
        print("STC_S163_SIMD_ABI_ACCEPT",json.dumps({"checks":4096,"simd_interval":2048,"xmm_registers":5,"block_sha256":digest(block50)}),flush=True)
        exe50=t/"xorprog";put(exe50,pe50)
        # Four live homes and an evaluation-stack sentinel across the block.
        dec50=[pair for i in range(7) for pair in ((11,0),(7,i))]
        dec50.extend(((1,0),(7,7)))
        hot50=[]
        for i in range(3,7):
            for _ in range(12):hot50.extend(((6,i),(1,0),(2,0),(8,i)))
        live50=dec50+hot50+[(1,0x0123456789abcdef)]+[(6,i) for i in range(3)]+[(50,0),(5,0),(8,7)]
        for i in (7,3,4,5,6):live50.extend(((6,i),(9,0)))
        live50.extend(((1,0),(10,0)))
        st,le50=run(native/"emitter",ir_program(live50));assert st==0
        live_exe50=t/"xorprog-live";put(live_exe50,le50)
        rng50=random.Random(153);checks50=0
        vals50=(0,1,2,3,7,255,256,257,258,1024,1<<32,1<<63,MAX-1,MAX)
        rows50=[(n,x,a) for n in vals50 for x in vals50 for a in vals50]
        rows50.extend(tuple(rng50.getrandbits(64) for _ in range(3)) for _ in range(2048))
        # Cover monotone no-wrap endpoints, exact wrap and reverse progression
        # at each power-of-two boundary, not just uniform full-width inputs.
        prefix_edges=set()
        for n in (255,256,257,258,1024,1025,1<<20,(1<<20)+1,1<<32,MAX):
            for a in (1,2,3,22,255,1<<16,1<<32,1<<63):
                span=(n-1)*a
                if span>MAX:continue
                for k in range(64):
                    for delta in (-1,0,1):
                        x=((1<<k)-span+delta)&MAX
                        prefix_edges.add((n,x,a))
                        prefix_edges.add((n,(x+span)&MAX,(-a)&MAX))
                for delta in (-1,0,1):
                    x=(MAX-span+delta)&MAX
                    prefix_edges.add((n,x,a))
                    prefix_edges.add((n,(x+span)&MAX,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(prefix_edges)))
        print("STC_S163_PREFIX_EDGES",json.dumps({"targeted":len(prefix_edges),"total_unique":len(rows50)}),flush=True)
        # All signed power-of-two stride widths, including 2^63, with
        # arbitrary n, wrap, reverse, low bits and period boundaries.
        pow_edges=set()
        for shift in range(64):
            for a in (1<<shift,(-(1<<shift))&MAX):
                for n in vals50:
                    for x in (0,1,(1<<shift)-1,1<<shift,MAX-1,MAX,rng50.getrandbits(64)):
                        pow_edges.add((n,x,a))
                for _ in range(30):
                    pow_edges.add((rng50.getrandbits(64),rng50.getrandbits(64),a))
        rows50=list(dict.fromkeys(rows50+sorted(pow_edges)))
        print("STC_S163_POW2_EDGES",json.dumps({"targeted":len(pow_edges),"total_unique":len(rows50)}),flush=True)
        # Preserve S153's exact seeded corpus. Add narrow-entry and descent
        # boundary cases with an independent seed; full u64 fallback remains.
        nr=random.Random(154)
        narrow_edges=set()
        edge32=(0,1,2,3,255,256,257,(1<<31)-1,1<<31,(1<<32)-2,(1<<32)-1,1<<32,(1<<32)+1,MAX)
        for n in edge32:
            for a in edge32:
                for x in edge32:
                    narrow_edges.add((n,x,a))
                    narrow_edges.add((n,x,(-a)&MAX))
        for width in (8,16,24,31,32,33,40,63,64):
            for _ in range(200):
                narrow_edges.add(tuple(nr.getrandbits(width) for _ in range(3)))
        rows50=list(dict.fromkeys(rows50+sorted(narrow_edges)))
        print("STC_S163_NARROW_EDGES",json.dumps({"targeted":len(narrow_edges),"total_unique":len(rows50)}),flush=True)
        # S155 reflection boundary: a=m/2 +/-1 and a near m; preserve all
        # previous exact corpus, including S154's independent narrow edges.
        rr=random.Random(155)
        reflection_edges=set()
        for k in range(2,64):
            m=1<<k
            for a in (m//2-1,m//2,m//2+1,m-2,m-1):
                for n in (1,2,3,255,256,257,32749,1<<24,MAX):
                    x=rr.getrandbits(64)
                    reflection_edges.add((n,x,a))
                    reflection_edges.add((n,x,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(reflection_edges)))
        print("STC_S163_REFLECTION_EDGES",json.dumps({"targeted":len(reflection_edges),"total_unique":len(rows50)}),flush=True)
        # Bias independent inputs toward first Euclidean quotient 1,2,3,4
        # and reflected terminal states. Preserve every prior exact row.
        terminal_edges=set()
        for k in range(9,64,3):
            m=1<<k
            for n in (256,257,1024,32749,1<<24):
                for q in (1,2,3,4):
                    for delta in (-1,0,1):
                        a=q*m//n+delta
                        if not 0<a<m:continue
                        for x in (0,1,m//2,m-1,MAX):
                            terminal_edges.add((n,x,a))
                            terminal_edges.add((n,x,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(terminal_edges)))
        print("STC_S163_TERMINAL_EDGES",json.dumps({"targeted":len(terminal_edges),"total_unique":len(rows50)}),flush=True)
        # First modulus is 2^k. Exercise the 128-bit product crossing
        # 64-bit boundary, shift=0/63, q=0 and maximum legal quotient.
        firstshift_edges=set()
        sr=random.Random(157)
        for k in range(1,64):
            m=1<<k
            for a in (1,3,m//2-1,m//2,m//2+1,m-1):
                if not 0<a<m:continue
                for n in (256,257,(1<<32)-1,1<<32,(1<<63)-1,1<<63,MAX):
                    x=sr.getrandbits(64)
                    firstshift_edges.add((n,x,a))
                    firstshift_edges.add((n,x,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(firstshift_edges)))
        print("STC_S163_FIRSTSHIFT_EDGES",json.dumps({"targeted":len(firstshift_edges),"total_unique":len(rows50)}),flush=True)
        # Cover every short length, all four tail residues, both dispatch
        # boundaries and signed/wrapping strides with independent inputs.
        short_edges=set()
        qr=random.Random(158)
        for n in range(258):
            for _ in range(8):
                short_edges.add((n,qr.getrandbits(64),qr.getrandbits(64)))
            for a in (0,1,2,3,22,MAX,MAX-1,MAX-2,1<<63):
                short_edges.add((n,MAX-10,a))
        rows50=list(dict.fromkeys(rows50+sorted(short_edges)))
        print("STC_S163_SHORT_EDGES",json.dumps({"targeted":len(short_edges),"total_unique":len(rows50)}),flush=True)
        # Test every SIMD length and every remainder, including both
        # dispatch boundaries; preserve all earlier deterministic inputs.
        se=random.Random(159)
        simd_edges=set()
        for n in range(44,260):
            for _ in range(12):
                simd_edges.add((n,se.getrandbits(64),se.getrandbits(64)))
            for a in (3,22,MAX-2,MAX-1,(1<<63)-1):
                simd_edges.add((n,MAX-3,a))
        rows50=list(dict.fromkeys(rows50+sorted(simd_edges)))
        print("STC_S163_SIMD_EDGES",json.dumps({"targeted":len(simd_edges),"total_unique":len(rows50)}),flush=True)
        for row in rows50:
            want=prog_oracle(*row)
            assert execute(exe50,pack(*row))==("EXECUTED",pack(want)),row
            keep=tuple(rng50.getrandbits(64) for _ in range(4))
            assert execute(live_exe50,pack(*row,*keep))==("EXECUTED",pack(want^0x0123456789abcdef,*keep)),row
            checks50+=1
        for bad in ([(11,0)]*2+[(50,0),(9,0),(1,0),(10,0)],[(11,0)]*3+[(50,1),(9,0),(1,0),(10,0)],[(11,0)]*3+[(51,0),(9,0),(1,0),(10,0)]):
            st,out=run(native/"emitter",ir_program(bad));assert st!=0 and not out
        print("STC_S163_XORPROG_ACCEPT",json.dumps({"oracle":checks50,"live_homes_and_stack":checks50,"invalid_ir":3,"block_bytes":len(block50),"block_sha256":digest(block50),"emitter_sha256":digest((native/"emitter").read_bytes())}),flush=True)
        guard=pack(0,0,0,49,11,0,7,0,11,0,7,1,11,0,7,2,11,0,7,3,11,0,7,4,1,0,7,5,1,0,7,6,1,0,7,7,6,5,6,0,12,0,15,45,6,1,6,2,4,0,6,3,6,4,4,0,2,0,8,6,6,7,6,6,5,0,8,7,6,1,1,1,2,0,8,1,6,3,1,1,2,0,8,3,6,5,1,1,2,0,8,5,16,16,6,7,9,0,1,0,10,0)
        raw=fixture("scheduled").encode()
        assert all(fixture(name).encode()==raw for name in ("large22","largegold","largeneg","scheduled_zero","scheduled_one","scheduled_negative","scheduled_pow2","scheduled_negpow2"))
        assert parser(native,raw)==(0,guard),("guard IR",parser(native,raw))
        kernel=source("xor_progression_floor.stc")
        status,kir=parser(native,kernel);assert status==0
        div_ir=lower(kir)
        mul_ir=lower_mul(div_ir)
        period_ir=lower_period(mul_ir)
        mask_ir=lower_mask(period_ir)
        divrem_ir=lower_divrem(mask_ir)
        reg_ir=lower_floorparity(divrem_ir)
        # Independent source-shaped construction: input n,a,b,c,d;
        # x=a*b+c*d, stride=b+d, opcode50(n,x,stride).
        wide_ir=ir_program([(11,0),(7,0),(11,0),(7,1),(11,0),(7,2),(11,0),(7,3),(11,0),(7,4),(6,0),(6,1),(6,2),(4,0),(6,3),(6,4),(4,0),(2,0),(6,2),(6,4),(2,0),(50,0),(9,0),(1,0),(10,0)])
        stage=t/"floor-rewrite";put(stage,compile_stc(native,source("rewrite_bootstrap_xor_floor_xorprog.stc")))
        assert stage.read_bytes()==compile_stc(native,source("rewrite_bootstrap_xor_floor_xorprog.stc"))
        assert run(stage,guard)==(0,wide_ir),("kernel IR differs",len(wide_ir),len(run(stage,guard)[1]))
        st,elf=run(native/"emitter",wide_ir);assert st==0
        assert elf.count(block50)==1
        software_target=t/"software-floor";st,div_elf=run(regparity/"emitter",reg_ir);assert st==0
        assert digest(div_elf)=="970b7c677bb1f4d68d6209b64f44f232dd6caea08bde1a9d237c5796be92d13b"
        put(software_target,div_elf)
        target=t/"floor";put(target,elf)
        st,old158_elf=run(s158/"emitter",wide_ir);assert st==0
        assert digest(old158_elf)=="49912aad9aa9022151b152244af0b031061d9c122b86e691609634493895cbf4"
        old158_target=t/"s158-floor";put(old158_target,old158_elf)
        old_fault=t/"s139-crash";put(old_fault,compile_stc(baseline,kernel))
        exact_fail=(256,6250411408478653282,974152318281172293,3841895690148760537,17472591755428379324)
        assert execute(old_fault,pack(*exact_fail))==("RUNTIME_EXIT_-11",b"")
        assert execute(target,pack(*exact_fail))==("EXECUTED",pack(0))
        # Unbounded independent Python floor-sum oracle; no STC limb arithmetic.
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
        rng=random.Random(0x139);tests=0;brutes=0
        for n in (0,1,2,3,7,127,255,256,257,1024,32749,1<<20,1<<40,1<<63,MAX-1,MAX):
            for stride in (0,1,2,22,256,1<<63,MAX-2,MAX,0x9e3779b97f4a7c15,rng.getrandbits(64)):
                a,b,c=(rng.getrandbits(64) for _ in range(3));d=(stride-b)&MAX
                words=(n,a,b,c,d);want=oracle(*words)
                if n<=1024:assert want==brute(*words);brutes+=1
                assert execute(target,pack(*words))==("EXECUTED",want),words
                assert execute(software_target,pack(*words))==("EXECUTED",want),words
                tests+=1
        for _ in range(128):
            words=tuple(rng.getrandbits(64) for _ in range(5));want=oracle(*words)
            assert execute(target,pack(*words))==("EXECUTED",want),words
            assert execute(software_target,pack(*words))==("EXECUTED",want),words;tests+=1
        # Targeted full-period overflow and parity cases, including
        # ctz(n)+ctz(stride)>=64. Independent bigint oracle on actual ELF.
        period_checks=0
        for n in (256,258,260,512,1024,1<<32,1<<63,MAX-1,MAX):
            for k in (0,1,2,7,16,31,32,47,62,63):
                for odd in (1,3,MAX):
                    stride=(odd<<k)&MAX
                    a,b,c=(rng.getrandbits(64) for _ in range(3));d=(stride-b)&MAX
                    words=(n,a,b,c,d);want=oracle(*words)
                    assert execute(target,pack(*words))==("EXECUTED",want),words
                    assert execute(software_target,pack(*words))==("EXECUTED",want),words
                    period_checks+=1
        print("STC_S163_PERIOD_ACCEPT",json.dumps({"checks":period_checks}),flush=True)
        mutants=[b"",guard+b"\0",guard+b"\xff"*1000]
        mutants.extend(guard[:i] for i in range(len(guard)))
        for i in range(len(guard)):
            x=bytearray(guard);x[i]^=1;mutants.append(bytes(x))
        for raw in mutants:assert run(stage,raw)==(0,raw),("fallback",len(raw))
        # Preserve the accepted array/GF2 passes. No benchmark input specialization.
        stagepaths={}
        for label,filename in (("driver","driver_bootstrap_xor_floor.stc"),("emitter","emit_bootstrap_xorprog_ssecompactfix_pipe.stc"),
            ("gf2","rewrite_bootstrap_gf2_adaptive_pipe.stc"),("array","rewrite_bootstrap_array_affine_pipe.stc"),
            ("floor","rewrite_bootstrap_xor_floor_xorprog_pipe.stc"),("parser",P104),("lexer",LX104),("framer","frame_bootstrap_native_argv.stc")):
            path=t/("native-"+label);put(path,compile_stc(native,source(filename)));stagepaths[label]=path
        env={"PATH":"","LANG":"C"};src=t/"source.stc"
        def comp(raw,name):
            src.write_bytes(raw)
            q=subprocess.run([stagepaths[k] for k in ("driver","emitter","gf2","array","floor","parser","lexer","framer")]+[src,name],cwd=t,env=env,capture_output=True,timeout=90)
            return q,t/name
        old_hashes={"array":"90c6d2d22601efb351dfec9aec950da4cc361c5060b97d00c8708f7e51a4dace","array_state":"063d0582456d1a4b47ae9f13de2ece3107dafb6b9388ced1e6b357893f1098b2"}
        array_new={name:compile_stc(native,source(("array_affine_sum.stc","array_affine_state.stc")[idx])) for idx,name in enumerate(old_hashes)}
        gf2_new=compile_stc(native,source("gf2_adaptive_kernel.stc"))
        collateral=0;collateral_checks=0
        changed=unchanged=0;frozen_checks=0
        for idx,name in enumerate(NAMES):
            raw=fixture(name).encode();q,path=comp(raw,"classic-"+str(idx))
            assert (q.returncode,q.stdout,q.stderr)==(0,b"",b""),(name,q.returncode,q.stderr)
            assert stat.S_IMODE(path.stat().st_mode)==0o700
            if raw==fixture("scheduled").encode():
                assert path.read_bytes()==elf;changed+=1
                r=random.Random(35035+idx);tr,ho,fin=sizes(name);prior=[words_for(name,n,r) for n in (*tr,*ho)]
                for n in fin:
                    words=words_for(name,n,r);assert execute(path,pack(*words))==("EXECUTED",oracle(*words));frozen_checks+=1
            else:
                expected=array_new[name] if name in old_hashes else compile_stc(native,raw)
                assert path.read_bytes()==expected,name
                old_expected=(digest(expected)==old_hashes[name]) if name in old_hashes else (expected==compile_stc(baseline,raw))
                if not old_expected:collateral+=1
                unchanged+=1
                r=random.Random(35035+idx);tr,ho,fin=sizes(name);prior=[words_for(name,n,r) for n in (*tr,*ho)]
                control=t/"control";put(control,compile_stc(baseline,raw) if name not in old_hashes else compile_stc(baseline,source(("array_affine_sum.stc","array_affine_state.stc")[idx])))
                for n in fin:
                    words=words_for(name,n,r);data=pack(*words)
                    want=execute(control,data);assert want[0]=="EXECUTED",(name,words,want)
                    assert execute(path,data)==want,(name,words)
                    collateral_checks+=1
        assert changed==9 and unchanged==121
        q,path=comp(gf2_source(False).encode(),"gf2")
        assert (q.returncode,q.stdout,q.stderr)==(0,b"",b"") and path.read_bytes()==gf2_new
        for record in json.loads(GF2.read_text())["rows"]:
            assert execute(path,bytes.fromhex(record["input"]))==("EXECUTED",bytes.fromhex(record["checksum"]))
        for i,raw in enumerate((b"let x=\nexit 0\n",b"exit 0\n"+b" "*(65537-7))):
            q,path=comp(raw,"invalid-"+str(i));assert q.returncode!=0 and not path.exists()
        keep=t/"keep";keep.write_bytes(b"SENTINEL")
        q,path=comp(fixture("scheduled").encode(),"keep");assert q.returncode!=0 and path.read_bytes()==b"SENTINEL"
        print("STC_S163_ACCEPT",json.dumps({"oracle":tests,"brute":brutes,"fallback_exact":len(mutants),"changed":changed,
            "unchanged":unchanged,"frozen_checks":frozen_checks,"collateral_changed_elf":collateral,"collateral_baseline_output_checks":collateral_checks,"gf2":15,"candidate_sha256":digest(elf),"candidate_bytes":len(elf),
            "source_exact_sha":os.environ["EXPECTED"],"production":False}),flush=True)
        # Reuse the accepted S138 benchmark emitter. Actual candidate IR
        # instrumented after five inputs; all machine code native STC.
        controlnames=(LEX,P107,"emit_bootstrap_xorprog_quad_clock.stc")
        controltimer=build(s158,t/"s158-clock-bootstrap",controlnames)
        controltimer=build(controltimer,t/"s158-clock-native",controlnames)
        controltimer=exact_rebuild(controltimer,t/"s158-clock-fixed",controlnames)
        assert digest((controltimer/"emitter").read_bytes())=="7fd1a7c394d9952b5a6aac90d7abc030440b0c2c9d49d640fabc79b9fe557dd9"
        names=(LEX,P107,"emit_bootstrap_xorprog_ssecompactfix_clock.stc")
        timer=build(native,t/"clock-bootstrap",names)
        timer=build(timer,t/"clock-native",names)
        timer=exact_rebuild(timer,t/"clock-fixed",names)
        timer=exact_rebuild(timer,t/"clock-fixed2",names)
        print("STC_S163_CLOCK",json.dumps({"emitter_sha256":digest((timer/"emitter").read_bytes())}),flush=True)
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
        st,plain=run(timer/"emitter",reg_ir);assert st==0 and plain==div_elf
        st,div_body=run(timer/"emitter",timed_ir(reg_ir,5));assert st==0
        assert digest(div_body)=="4a745078335a3172ce576403530304fa31bd3994659f11ce3ae27af04749f64c"
        software_body=t/"body-division-floor";put(software_body,div_body)
        st,plain=run(timer/"emitter",wide_ir);assert st==0 and plain==elf
        st,wide_body=run(timer/"emitter",timed_ir(wide_ir,5));assert st==0
        body=t/"body-wide-floor";put(body,wide_body)
        st,plain=run(controltimer/"emitter",wide_ir);assert st==0 and plain==old158_elf
        st,old158_body_elf=run(controltimer/"emitter",timed_ir(wide_ir,5));assert st==0
        assert digest(old158_body_elf)=="22e012a436d6f2406fa59fda2421bbe1a7254e9abd672fc8cf49bbbe1ae4bd8e"
        old158_body=t/"s158-body";put(old158_body,old158_body_elf)
        print("STC_S163_CONTROL",json.dumps({"s158_elf":digest(old158_elf),"s158_body":digest(old158_body_elf)}),flush=True)
        assert wide_body.count(bytes.fromhex("b8e4000000bf04000000"))==2
        print("STC_S163_WIDE_BINDING",json.dumps({"software_ir_ops":222,"wide_ir_ops":25,
            "software_elf_sha256":digest(software_target.read_bytes()),"wide_elf_sha256":digest(elf),
            "wide_body_sha256":digest(wide_body),"software_body_sha256":digest(software_body.read_bytes())}),flush=True)
        old=t/"old-s131";put(old,compile_stc(baseline,fixture("scheduled").encode()))
        launcher=t/"launcher";subprocess.run([os.environ["CC"],"-std=c17","-O2",FROZEN/"launch.c","-o",launcher],check=True)
        rivals=("gcc","clang","g++","clang++","rustc")
        def stats(a):
            s=sorted(a);m=statistics.median(s)
            return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
        def goal(s):
            k=min(rivals,key=lambda k:s[k]["median_ns"]);a=s["stc"]["median_ns"];b=s[k]["median_ns"]
            return {"fastest":k,"stc_ns":a,"rival_ns":b,"speedup":b/a,"fivefold":5*a<=b}
        cpu=next((x.split(":",1)[1].strip() for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),"unknown")
        for name in ("large22","largegold","largeneg","scheduled","scheduled_zero","scheduled_one","scheduled_negative","scheduled_pow2","scheduled_negpow2"):
            idx=NAMES.index(name);paths={"stc":target,"s158":old158_target};bodies={"stc":body,"s158":old158_body};meta={}
            for k in rivals:
                for timed in (False,True):
                    exe=t/(name+"-"+k+("-body" if timed else ""))
                    if k=="rustc":
                        cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",FROZEN/"reference.rs"]
                        if not timed:cmd+=["--cfg","ordinary"]
                    else:
                        cmd=[k,"-O3","-march=native","-x","c++" if "++" in k else "c","-std=c++20" if "++" in k else "-std=c17",f"-DCASE={idx}",FROZEN/"reference.c"]
                        if not timed:cmd+=["-DORDINARY"]
                    cmd+=["-o",exe];subprocess.run(cmd,env=dict(os.environ,CASE=str(idx)),check=True,capture_output=True,timeout=120)
                    (bodies if timed else paths)[k]=exe
                    meta[k+("-body" if timed else "")]={"argv":list(map(str,cmd)),"sha256":digest(exe.read_bytes()),"version":subprocess.check_output([k,"--version"],text=True).splitlines()[0]}
            print("STC_S163_PROVENANCE",json.dumps({"name":name,"cpu":cpu,"rivals":meta,"source_exact_sha":os.environ["EXPECTED"]}),flush=True)
            r=random.Random(35035+idx);tr,ho,fin=sizes(name);prior=[words_for(name,n,r) for n in (*tr,*ho)];final=[words_for(name,n,r) for n in fin]
            for words in final:
                data=pack(*words);want=oracle(*words)
                for k,path in paths.items():assert execute(path,data)==("EXECUTED",want),(name,k,words)
                assert execute(old,data)==("EXECUTED",want)
            for pos in (4,3,5):
                words=final[pos];data=pack(*words);want=oracle(*words)
                keys=list(paths);wall={k:[] for k in keys};bs={k:[] for k in keys}
                for j in range(106):
                    order=keys[:];r.shuffle(order)
                    for k in order:
                        v=measured(bodies[k],data,want)
                        if j>=5:bs[k].append(v)
                for j in range(36):
                    order=keys[:];r.shuffle(order)
                    for k in order:
                        begin=time.perf_counter_ns();got=execute(paths[k],data);elapsed=time.perf_counter_ns()-begin
                        assert got==("EXECUTED",want)
                        if j>=5:wall[k].append(elapsed)
                inp=t/"native-input";inp.write_bytes(data)
                q=subprocess.run([launcher,inp,*[paths[k] for k in keys]],capture_output=True,check=True,timeout=180,text=True)
                ns={k:[] for k in keys}
                for line in q.stdout.splitlines():
                    k,v=map(int,line.split());ns[keys[k]].append(v)
                assert all(len(v)==101 for v in ns.values())
                wall={k:stats(v) for k,v in wall.items()};ns={k:stats(v) for k,v in ns.items()};bs={k:stats(v) for k,v in bs.items()}
                old_samples=[]
                for _ in range(5):
                    begin=time.perf_counter_ns();got=execute(old,data);elapsed=time.perf_counter_ns()-begin
                    assert got==("EXECUTED",want);old_samples.append(elapsed)
                print("STC_S163_SCORE",json.dumps({"name":name,"n":str(words[0]),"cpu":cpu,"position":pos,
                    "body":bs,"process":wall,"native_process":ns,"body_goal":goal(bs),"process_goal":goal(wall),"native_goal":goal(ns),
                    "s158_over_stc_body":bs["s158"]["median_ns"]/bs["stc"]["median_ns"],"s158_over_stc_native":ns["s158"]["median_ns"]/ns["stc"]["median_ns"],
                    "s131_wall_separate_5":stats(old_samples),"s131_over_stc_wall":statistics.median(old_samples)/wall["stc"]["median_ns"]}),flush=True)
if __name__=="__main__":
    if sys.argv[1:]==["--pin-preflight"]:preflight_opcode_pins()
    else:main()

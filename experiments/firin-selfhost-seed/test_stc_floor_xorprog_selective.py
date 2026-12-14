"""S177 selective experimental STC emitter: exact S171 for bounded straight-line work; S175 for potentially repeated work."""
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

def pin_preflight():
    import ast, re, hashlib
    parsed=ast.parse(pathlib.Path(__file__).read_bytes())
    pins={"block50":(1296,"0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"),"wideblock50":(2088,"dcf93966733b1fa78c6fc3381a45b07d58620dc8c7b5585aa03e2f644ac027be")}
    expected={}
    for key,(size,pin) in pins.items():
        expr=[n.value for n in ast.walk(parsed) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==key for t in n.targets)]
        assert len(expr)==1
        data=bytes.fromhex(ast.literal_eval(expr[0].args[0]))
        assert len(data)==size and hashlib.sha256(data).hexdigest()==pin
        expected[key]=data
    for suffix in ("","_pipe","_clock"):
        src=(ROOT/("emit_bootstrap_xorprog_selective"+suffix+".stc")).read_bytes()
        words=re.findall(rb"if op==50\nif widegate\[0\]==1\n((?:write64 [0-9]+\n)+)else\n((?:write64 [0-9]+\n)+)end\nend",src)
        assert len(words)==1
        for key,w in zip(("wideblock50","block50"),words[0]):
            data=b"".join(int(line.split()[1]).to_bytes(8,"little") for line in w.splitlines())
            assert data==expected[key] and hashlib.sha256(data).hexdigest()==pins[key][1]
    print("STC_S177_PIN_ACCEPT",json.dumps({"checks":8,"pins":pins}),flush=True)

def main():
    pin_preflight()
    bundle=pathlib.Path(sys.argv[1]).resolve()
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    original_affinity=os.sched_getaffinity(0)
    os.sched_setaffinity(0,{min(original_affinity)})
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
        print("STC_S177_AND_ACCEPT",json.dumps({"checks":and_checks,"invalid_ir":4,"emitter_sha256":digest((native/"emitter").read_bytes())}),flush=True)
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
        print("STC_S177_DIVREM_ACCEPT",json.dumps({"checks":checks,"runtime_rejects":rejects,"invalid_ir":invalids,"emitter_sha256":digest((native/"emitter").read_bytes())}),flush=True)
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
        print("STC_S177_FLOORPARITY_ACCEPT",json.dumps({"oracle":checks49,"live_homes_and_stack":checks49,"zero_modulus":len(vals49),"invalid_ir":len(invalid49),"emitter_sha256":digest((native/"emitter").read_bytes()),"primitive_sha256":digest(pe)}),flush=True)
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
        names=(LEX,P107,"emit_bootstrap_xorprog_leaf.stc")
        native=build(s158,t/"leaf-bootstrap",names)
        native=build(native,t/"leaf-native",names)
        native=exact_rebuild(native,t/"leaf-fixed",names)
        native=exact_rebuild(native,t/"leaf-fixed2",names)
        s164=native
        assert digest((s164/"emitter").read_bytes())=="94861f952d544041ded5d1c21af8df49ed1db1bb9dc63913234cd2888b846454"
        names=(LEX,P107,"emit_bootstrap_xorprog_prod1.stc")
        native=build(s164,t/"prod1-bootstrap",names)
        native=build(native,t/"prod1-native",names)
        native=exact_rebuild(native,t/"prod1-fixed",names)
        native=exact_rebuild(native,t/"prod1-fixed2",names)
        s166=native
        assert digest((s166/"emitter").read_bytes())=="d97852b072be469398fefcf8b3e23d4708285907d02ace9cf74b7d4ed0670d5b"
        names=(LEX,P107,"emit_bootstrap_xorprog_bqone.stc")
        native=build(s166,t/"bqone-bootstrap",names)
        native=build(native,t/"bqone-native",names)
        native=exact_rebuild(native,t/"bqone-fixed",names)
        native=exact_rebuild(native,t/"bqone-fixed2",names)
        s167=native
        assert digest((s167/"emitter").read_bytes())=="4fb968e79627036fb1abe4087da51609adc3dd5f5b837ce357294c0142fc4d82"
        names=(LEX,P107,"emit_bootstrap_xorprog_prodterm.stc")
        native=build(s167,t/"prodterm-bootstrap",names)
        native=build(native,t/"prodterm-native",names)
        native=exact_rebuild(native,t/"prodterm-fixed",names)
        native=exact_rebuild(native,t/"prodterm-fixed2",names)
        s168=native
        assert digest((s168/"emitter").read_bytes())=="aecaa6d92fbb8c1acfad4ca59a690e083d77239195506fb00c1e9a6561dbe68d"
        names=(LEX,P107,"emit_bootstrap_xorprog_sse2wide.stc")
        native=build(s168,t/"s169-bootstrap",names)
        native=build(native,t/"s169-native",names)
        native=exact_rebuild(native,t/"s169-fixed",names)
        s169=exact_rebuild(native,t/"s169-fixed2",names)
        assert digest((s169/"emitter").read_bytes())=="f51cfa4706992f9678724de92805b18ef2f5d46ab594c0b459a5d825517c99a8"
        names=(LEX,P107,"emit_bootstrap_xorprog_shortexit.stc")
        native=build(s169,t/"s171-bootstrap",names)
        native=build(native,t/"s171-native",names)
        native=exact_rebuild(native,t/"s171-fixed",names)
        s171=exact_rebuild(native,t/"s171-fixed2",names)
        assert digest((s171/"emitter").read_bytes())=="9602c95a72f2590c792d6b5eac3877368ed470dad17f0138640a59f71b59aa31"
        ctl175names=(LEX,P107,"emit_bootstrap_xorprog_affinity.stc")
        s175=build(s171,t/"s175-bootstrap",ctl175names)
        s175=build(s175,t/"s175-native",ctl175names)
        s175=exact_rebuild(s175,t/"s175-fixed",ctl175names)
        assert digest((s175/"emitter").read_bytes())=="117836bffcabdbd1ecae6eeb22804e8b82f3a0f5e273060b97ae9e246da80217"
        names=(LEX,P107,"emit_bootstrap_xorprog_selective.stc")
        native=build(s175,t/"sse2wide-bootstrap",names)
        native=build(native,t/"sse2wide-native",names)
        native=exact_rebuild(native,t/"sse2wide-fixed",names)
        native=exact_rebuild(native,t/"sse2wide-fixed2",names)
        def prog_oracle(n,x,stride):
            return sum(parity_oracle(n,1<<i,stride,x)<<i for i in range(64))
        direct50=[(11,0)]*3+[(50,0),(9,0),(1,0),(10,0)]
        st,pe50=run(native/"emitter",ir_program(direct50));assert st==0
        block50=bytes.fromhex("59585a4883fa017709480f42c2e98d0000004885c97509f6c201480f44c1eb7f4889cf48f7df480f48f9488d77ff4885f7757b4839cf740b488d72ff480faff14801f0488d77ff4821c6f6c201750231f6480fbccf48d3e8488d7c10ff48ffc84889fa48d1ea83e20140f6c701488d3c1748f7d2488d5202480f45fa4889c248d1ea83e201a801488d041048f7d2488d5202480f45c24831f848d3e04831f050e96b04000090909090909090909053415041514152415341544155415641574989d44989c54989ce31db4981fc00010000724f4981fc0080000077394c89f048f7d84d85f6490f49c6480fbcc848d3e84889c748c1e820741c488d77ff4821f7488d77ff4821f7488d77ff4821f77405e9bb020000e99700000090909090909090904983fc0c72754c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f842d0200004c31eb83f9010f84210200004c31c383f9020f84150200004831d3e90d0200004c31eb4d01f549ffcc0f8576ffffffe9f90100004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f846b0100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9cb0000004983f80175184d39cb0f82120100004c89d831d249f7f131c6e9030100004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72234c89d84c29c84c39c873084989c34431c6eb104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275254c39c80f82890000004889c74c29cf4c39cf73114c39d772794889f831d249f7f231c6eb6d49f7f14989c04989d34c89cf4d89d14989fae935ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae9dffeffff40f6c60174034c31fb4d01ff4985cf0f8595feffff4889d8415f415e415d415c415b415a415941585b50e94c010000900f1f04006690e93f0100004881ec90000000f30f7f0424f30f7f4c2410f30f7f542420f30f7f5c2430f30f7f642440f30f7f6c2450f30f7f742460f30f7f7c2470f3440f7f84248000000066490f6ec54b8d44350066480f6ec8660f6cc14b8d0436664c0f6ec066450f6cc0660f6fc866410fd4c8660f6fd166410fd4d0660f6fda66410fd4d866410f73f0024c89e183e10749c1ec03660fefe4660fefed660feff6660fefff660fefe066410fd4c0660fefe966410fd4c8660feff266410fd4d0660feffb66410fd4d849ffcc75d7660fefe5660fefe6660fefe766490f7ec5660f6fc4660f73d808660fefc466480f7ec3f30f6f0424f30f6f4c2410f30f6f542420f30f6f5c2430f30f6f642440f30f6f6c2450f30f6f742460f30f6f7c2470f3440f6f8424800000004881c49000000085c90f84aafeffff4c31eb4d01f5ffc975f6e99bfeffff90")
        wideblock50=bytes.fromhex("59585a4883fa017709480f42c2e98d0000004885c97509f6c201480f44c1eb7f4889cf48f7df480f48f9488d77ff4885f7757b4839cf740b488d72ff480faff14801f0488d77ff4821c6f6c201750231f6480fbccf48d3e8488d7c10ff48ffc84889fa48d1ea83e20140f6c701488d3c1748f7d2488d5202480f45fa4889c248d1ea83e201a801488d041048f7d2488d5202480f45c24831f848d3e04831f050e98307000090909090909090909053415041514152415341544155415641574989d44989c54989ce31db4981fc00010000724f4981fc0080000077394c89f048f7d84d85f6490f49c6480fbcc848d3e84889c748c1e820741c488d77ff4821f7488d77ff4821f7488d77ff4821f77405e9fb030000e99700000090909090909090904983fc0c72754c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f842d0200004c31eb83f9010f84210200004c31c383f9020f84150200004831d3e90d0200004c31eb4d01f549ffcc0f8576ffffffe9f90100004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f846b0100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9cb0000004983f80175184d39cb0f82120100004c89d831d249f7f131c6e9030100004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72234c89d84c29c84c39c873084989c34431c6eb104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275254c39c80f82890000004889c74c29cf4c39cf73114c39d772794889f831d249f7f231c6eb6d49f7f14989c04989d34c89cf4d89d14989fae935ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae9dffeffff40f6c60174034c31fb4d01ff4985cf0f8595feffff4889d8415f415e415d415c415b415a415941585b50e964040000900f1f04006690e9580400004881ec90000000f30f7f0424f30f7f4c2410f30f7f542420f30f7f5c2430f30f7f642440f30f7f6c2450f30f7f742460f30f7f7c2470f3440f7f84248000000066490f6ec54b8d44350066480f6ec8660f6cc14b8d0436664c0f6ec066450f6cc0660f6fc866410fd4c8660f6fd166410fd4d0660f6fda66410fd4d866410f73f0024c89e183e10749c1ec03660fefe4660fefed660feff6660fefff660fefe066410fd4c0660fefe966410fd4c8660feff266410fd4d0660feffb66410fd4d849ffcc75d7660fefe5660fefe6660fefe766490f7ec5660f6fc4660f73d808660fefc466480f7ec3f30f6f0424f30f6f4c2410f30f6f542420f30f6f5c2430f30f6f642440f30f6f6c2450f30f6f742460f30f6f7c2470f3440f6f8424800000004881c49000000085c90f84aafeffff4c31eb4d01f5ffc975f6e99bfeffff904981fc000400000f82030100008b85e8fdffff3d020000800f84f70000003d010000800f84e70000003d000010000f83dc0000004401e03d00001000730b8985e8fdffffe9c70000004881ec80000000b8cc00000031ffbe800000004889e20f054885c07e41483d800000007739a807753531ff31c9488b140c4885d2741285ff7524488d72ff4885d6751bbf010000004883c1084839c172dc85ff74094881c480000000eb094881c480000000eb5631c031c90fa283f807724bb80100000031c90fa281e10000001c81f90000001c753431c90f01d025e60000003de60000007523b80700000031c90fa281e32000010081fb20000100750cc785e8fdffff02000080eb0fc785e8fdffff01000080e9abfdffff4881ec8002000062f1fe487f042462f1fe487f4c240162f1fe487f54240262f1fe487f5c240362f1fe487f64240462f1fe487f6c240562f1fe487f74240662f1fe487f7c24076271fe487f4424084c89e848898424400200004c01f048898424480200004c01f048898424500200004c01f048898424580200004c01f048898424600200004c01f048898424680200004c01f048898424700200004c01f048898424780200004c01f062f1fe486f442409496bc608c461f96ec06252fd4859c062d1fd48d4c862d1f548d4d062d1ed48d4d8496bc620c461f96ec06252fd4859c04c89e031d2b92000000048f7f14989c489d162f1dd48efe462f1d548efed62f1cd48eff662f1c548efff62f1dd48efe062d1fd48d4c062f1d548efe962d1f548d4c862f1cd48eff262d1ed48d4d062f1c548effb62d1e548d4d849ffcc75cb62f1dd48efe562f1dd48efe662f1dd48efe7c4c1f97ec562f1fe487f64240931db48339c244002000048339c244802000048339c245002000048339c245802000048339c246002000048339c246802000048339c247002000048339c247802000062f1fe486f042462f1fe486f4c240162f1fe486f54240262f1fe486f5c240362f1fe486f64240462f1fe486f6c240562f1fe486f74240662f1fe486f7c24076271fe486f4424084881c48002000085c9740a4c31eb4d01f5ffc975f6e983fbffff90")
        assert pe50.count(block50)==1 and digest(block50)=="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547"
        assert run(s171/"emitter",ir_program(direct50))==(0,pe50)
        assert wideblock50 not in pe50
        exe50=t/"xorprog";put(exe50,pe50)
        assert struct.unpack_from("<QQ",pe50,96)==(len(pe50),len(pe50))
        # Execute the actual generated block, not a copy from the source fixture.
        import ctypes
        offset=pe50.index(block50)
        (t/"s169-emitted.bin").write_bytes(pe50[offset:offset+len(block50)])
        lib=t/"s169-abi.so"
        subprocess.run([os.environ["CC"],"-shared","-fPIC","-o",str(lib),str(ROOT/"test_xorprog_sse2wide_abi.S")],cwd=t,check=True)
        abi=ctypes.CDLL(str(lib)).check169
        abi.argtypes=[ctypes.c_uint64]*3
        abi.restype=ctypes.c_int
        ar=random.Random(170)
        for i in range(4096):
            n=ar.randrange(256,32769) if i<2048 else ar.choice([0,1,127,255,32769,MAX,ar.getrandbits(64)])
            a=ar.getrandbits(64)|0x100000001
            x=ar.getrandbits(64)
            assert abi(n,x,a)==1,(i,n,x,a)
            assert execute(exe50,pack(n,x,a))==("EXECUTED",pack(prog_oracle(n,x,a))),(i,n,x,a)
        print("STC_S177_SSE2_ABI",json.dumps({"checks":4096,"oracle":4096,"xmm":9,"gp":9,"stack_canaries":2,"sha256":digest(block50)}),flush=True)
        # Real emitted repeated-kernel ELF: persistent frame, back edge, input-dependent accumulator.
        repeat=[pair for i in range(4) for pair in ((11,0),(7,i))]
        repeat.extend(((1,0),(7,4),(1,0),(7,5)))
        begin=len(repeat)
        repeat.extend(((6,4),(6,3),(12,0),(15,0),(6,0),(6,1),(6,4),(2,0),(6,2),(50,0),(6,5),(5,0),(8,5),(6,4),(1,1),(2,0),(8,4),(16,begin)))
        end=len(repeat);repeat[begin+3]=(15,end)
        repeat.extend(((6,5),(9,0),(1,0),(10,0)))
        repeated_ir=ir_program(repeat)
        st,newrep=run(native/"emitter",repeated_ir);assert st==0 and newrep.count(wideblock50)==1
        assert run(s175/"emitter",repeated_ir)==(0,newrep)
        assert block50 not in newrep
        st,oldrep=run(s171/"emitter",repeated_ir);assert st==0
        newpath=t/"s175-repeat";oldpath=t/"s171-repeat";put(newpath,newrep);put(oldpath,oldrep)
        assert bytes.fromhex("554889e54881ec20020000") in newrep
        assert bytes.fromhex("c785e8fdffff00000000") in newrep
        cases=0;multi=0
        for n in (0,1,127,1024,20000,32749,32769):
            for calls in (0,1,8,64,128):
                x=0x123456789abcdef;a=0x9e3779b97f4a7c15
                want=0
                for j in range(calls):want^=prog_oracle(n,(x+j)&MAX,a)
                data=pack(n,x,a,calls);expected=pack(want)
                assert execute(newpath,data)==("EXECUTED",expected),(n,calls)
                assert execute(oldpath,data)==("EXECUTED",expected),(n,calls)
                cases+=1
                if len(original_affinity)>1:
                    q=subprocess.run([newpath],input=data,capture_output=True,timeout=12,preexec_fn=lambda:os.sched_setaffinity(0,original_affinity))
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b""),(n,calls)
                    multi+=1
        print("STC_S177_REPEAT_ELF",json.dumps({"cases":cases,"multi":multi,"candidate":digest(newrep),"control":digest(oldrep)}),flush=True)
        # Exact straight-line boundary and unrelated/noncrossing backedge.
        selected_cases=0
        for count in (0,1,30,31,32,33,64):
            for n in (0,1024,32768):
                x=0x123456789abcdef;a=0x9e3779b97f4a7c15
                ops=[(1,n),(1,x),(1,a),(50,0),(9,0)]*count+[(1,0),(10,0)]
                raw=ir_program(ops);st,got=run(native/"emitter",raw);assert st==0
                ref=s175 if count>=32 else s171
                assert run(ref/"emitter",raw)==(0,got),(count,n)
                assert got.count(wideblock50 if count>=32 else block50)==count
                assert (block50 if count>=32 else wideblock50) not in got
                exe=t/"s177-static";put(exe,got)
                assert execute(exe,b"")==("EXECUTED",pack(*[prog_oracle(n,x,a)]*count)),(count,n)
                selected_cases+=1
        print("STC_S177_STATIC_BOUNDARY",json.dumps({"cases":selected_cases,"exact_controls":True}),flush=True)
        # Kernel before a loop: the backedge does not cover it; no wide frame.
        # Declare the loop counter in the mandatory declaration prefix.
        def noncrossing_fixture(prefix):
            ops=list(prefix)
            loop=len(ops)
            ops.extend(((6,0),(1,5),(12,0),(15,0),(6,0),(1,1),(2,0),(8,0),(16,loop)))
            ops[loop+3]=(15,len(ops));ops.extend(((6,0),(9,0),(1,0),(10,0)))
            return ops
        invalid=ir_program(noncrossing_fixture([(1,3),(1,4),(1,5),(50,0),(9,0),(1,0),(7,0)]))
        for label,compiler in (("s171",s171),("s175",s175),("selective",native)):
            status,output=run(compiler/"emitter",invalid)
            assert status!=0 and not output,("late declaration accepted",label,status,len(output))
        ops=noncrossing_fixture([(1,0),(7,0),(1,3),(1,4),(1,5),(50,0),(9,0)])
        raw=ir_program(ops);st,got=run(native/"emitter",raw)
        assert st==0 and got.count(block50)==1 and wideblock50 not in got,("valid noncrossing",st,len(got),got.count(block50),got.count(wideblock50))
        assert run(s171/"emitter",raw)==(0,got)
        exe=t/"s177-noncrossing";put(exe,got)
        assert execute(exe,b"")==("EXECUTED",pack(prog_oracle(3,4,5),5))
        selected_cases+=1
        print("STC_S177_SELECTIVE_ELF",json.dumps({"cases":selected_cases,"straight_line_31_32":True,"noncrossing_backedge":True,"late_declaration_rejects":3,"repeat_exact_s175":True,"single_exact_s171":True}),flush=True)
        # Native tests execute the opcode extracted from the actual STC ELF.
        import s172_cache_probe as cacheprobe
        cwd=pathlib.Path.cwd()
        try:
            os.chdir(t)
            (t/"candidate.bin").write_bytes(newrep[newrep.index(wideblock50):newrep.index(wideblock50)+len(wideblock50)])
            st,oldpe=run(s171/"emitter",ir_program(direct50));assert st==0
            oldblock=bytes.fromhex("59585a4883fa017709480f42c2e98d0000004885c97509f6c201480f44c1eb7f4889cf48f7df480f48f9488d77ff4885f7757b4839cf740b488d72ff480faff14801f0488d77ff4821c6f6c201750231f6480fbccf48d3e8488d7c10ff48ffc84889fa48d1ea83e20140f6c701488d3c1748f7d2488d5202480f45fa4889c248d1ea83e201a801488d041048f7d2488d5202480f45c24831f848d3e04831f050e96b04000090909090909090909053415041514152415341544155415641574989d44989c54989ce31db4981fc00010000724f4981fc0080000077394c89f048f7d84d85f6490f49c6480fbcc848d3e84889c748c1e820741c488d77ff4821f7488d77ff4821f7488d77ff4821f77405e9bb020000e99700000090909090909090904983fc0c72754c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f842d0200004c31eb83f9010f84210200004c31c383f9020f84150200004831d3e90d0200004c31eb4d01f549ffcc0f8576ffffffe9f90100004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f846b0100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9cb0000004983f80175184d39cb0f82120100004c89d831d249f7f131c6e9030100004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72234c89d84c29c84c39c873084989c34431c6eb104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275254c39c80f82890000004889c74c29cf4c39cf73114c39d772794889f831d249f7f231c6eb6d49f7f14989c04989d34c89cf4d89d14989fae935ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae9dffeffff40f6c60174034c31fb4d01ff4985cf0f8595feffff4889d8415f415e415d415c415b415a415941585b50e94c010000900f1f04006690e93f0100004881ec90000000f30f7f0424f30f7f4c2410f30f7f542420f30f7f5c2430f30f7f642440f30f7f6c2450f30f7f742460f30f7f7c2470f3440f7f84248000000066490f6ec54b8d44350066480f6ec8660f6cc14b8d0436664c0f6ec066450f6cc0660f6fc866410fd4c8660f6fd166410fd4d0660f6fda66410fd4d866410f73f0024c89e183e10749c1ec03660fefe4660fefed660feff6660fefff660fefe066410fd4c0660fefe966410fd4c8660feff266410fd4d0660feffb66410fd4d849ffcc75d7660fefe5660fefe6660fefe766490f7ec5660f6fc4660f73d808660fefc466480f7ec3f30f6f0424f30f6f4c2410f30f6f542420f30f6f5c2430f30f6f642440f30f6f6c2450f30f6f742460f30f6f7c2470f3440f6f8424800000004881c49000000085c90f84aafeffff4c31eb4d01f5ffc975f6e99bfeffff90")
            assert digest(oldblock)=="0fb365603f9583cc1678507f9bdd4ac56dd5fdec0f59976ef1d7f5c60115f547" and oldpe.count(oldblock)==1
            (t/"base.bin").write_bytes(oldblock)
            cacheprobe.abi()
            flags=[os.environ["CC"],"-O3","-Wall","-Wextra","-Werror","-march=x86-64"]
            gate=ROOT/"s170_isa_gate.S";wrap=ROOT/"s172_cache_wrap.S"
            subprocess.run(flags+[ROOT/"s173_work_probe.c",wrap,gate,"-o","s175-probe"],check=True)
            subprocess.run([t/"s175-probe"],check=True,timeout=120)
            subprocess.run(flags+[ROOT/"s173_work_abi.c","abi.S",gate,"-o","s175-abi"],check=True)
            q=subprocess.run([t/"s175-abi"],timeout=120)
            if q.returncode==77:print("STC_S177_WIDE_ABI_SKIP",flush=True)
            else:q.check_returncode()
            subprocess.run(flags+[ROOT/"s175_multi.c",wrap,"-o","s175-multi"],check=True)
            q=subprocess.run([t/"s175-multi"],timeout=120,preexec_fn=lambda:os.sched_setaffinity(0,original_affinity))
            if q.returncode==77:print("STC_S177_MULTI_SKIP",flush=True)
            else:q.check_returncode()
        finally:os.chdir(cwd)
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
        assert run(s171/"emitter",ir_program(live50))==(0,le50)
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
        print("STC_S177_PREFIX_EDGES",json.dumps({"targeted":len(prefix_edges),"total_unique":len(rows50)}),flush=True)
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
        print("STC_S177_POW2_EDGES",json.dumps({"targeted":len(pow_edges),"total_unique":len(rows50)}),flush=True)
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
        print("STC_S177_NARROW_EDGES",json.dumps({"targeted":len(narrow_edges),"total_unique":len(rows50)}),flush=True)
        # S155 reflection boundary: a=m/2 +/-1 and a near m; preserve all
        # previous exact corpus, including S154's independent narrow edges.
        reflection_rng=random.Random(155)
        reflection_edges=set()
        for k in range(2,64):
            m=1<<k
            for a in (m//2-1,m//2,m//2+1,m-2,m-1):
                for n in (1,2,3,255,256,257,32749,1<<24,MAX):
                    x=reflection_rng.getrandbits(64)
                    reflection_edges.add((n,x,a))
                    reflection_edges.add((n,x,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(reflection_edges)))
        print("STC_S177_REFLECTION_EDGES",json.dumps({"targeted":len(reflection_edges),"total_unique":len(rows50)}),flush=True)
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
        print("STC_S177_TERMINAL_EDGES",json.dumps({"targeted":len(terminal_edges),"total_unique":len(rows50)}),flush=True)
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
        print("STC_S177_FIRSTSHIFT_EDGES",json.dumps({"targeted":len(firstshift_edges),"total_unique":len(rows50)}),flush=True)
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
        print("STC_S177_SHORT_EDGES",json.dumps({"targeted":len(short_edges),"total_unique":len(rows50)}),flush=True)
        sr=random.Random(159)
        simd_edges=set()
        for n in range(44,260):
            for _ in range(12):
                simd_edges.add((n,sr.getrandbits(64),sr.getrandbits(64)))
            for a in (3,22,MAX-2,MAX-1,(1<<63)-1):
                simd_edges.add((n,MAX-3,a))
        signed_edges={(n,x,(-(1<<k))&MAX) for k in range(64) for n in (0,1,2,3,7,12,47,48,127,255,256,257,MAX) for x in (0,1,2,3,(1<<k)-1,1<<k,MAX)}
        lr=random.Random(164)
        leaf_edges={(n,lr.getrandbits(64),a) for n in (0,1,2,3,MAX,1<<63) for k in range(64) for a in (0,1<<k,(-(1<<k))&MAX)}
        rows50=list(dict.fromkeys(rows50+sorted(simd_edges|signed_edges|leaf_edges)))
        print("STC_S177_LEAF_EDGES",json.dumps({"simd":len(simd_edges),"signed":len(signed_edges),"leaf":len(leaf_edges),"total_unique":len(rows50)}),flush=True)
        # Reflection guarantees the previous modulus is >= twice the next.
        # Probe around q=2 and neighboring quotient boundaries, including
        # full-width products and both signs. Independent oracle retained.
        qr=random.Random(165)
        qedges=set()
        for k in range(1,64):
            m=1<<k
            for q in (2,3,4,5):
                for delta in (-1,0,1):
                    a=m//q+delta
                    if 0<a<m:
                        for n in (256,257,1<<20,MAX):
                            qedges.add((n,qr.getrandbits(64),a))
                            qedges.add((n,qr.getrandbits(64),(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(qedges)))
        print("STC_S177_QTWO_EDGES",json.dumps({"targeted":len(qedges),"total_unique":len(rows50)}),flush=True)
        # Products near a modulus crossing, plus neighboring terminal
        # quotient boundaries. Both independent signs and full widths.
        pr=random.Random(166)
        prod_edges=set()
        for k in range(2,64):
            m=1<<k
            for n in (256,257,1024,32749,1<<20):
                for q in (1,2,3):
                    for delta in (-1,0,1):
                        a=q*m//n+delta
                        if not 0<a<m:continue
                        for x in (0,m-1,pr.getrandbits(64)):
                            prod_edges.add((n,x,a))
                            prod_edges.add((n,x,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(prod_edges)))
        print("STC_S177_PRODUCT_EDGES",json.dumps({"targeted":len(prod_edges),"total_unique":len(rows50)}),flush=True)
        # Offset near modulus crossings, for both signs and full widths.
        br=random.Random(167)
        bedges=set()
        for k in range(1,64):
            m=1<<k
            for a in (m//3-1,m//3,m//3+1,m//2-1,m//2+1,m-1):
                if not 0<a<m:continue
                for n in (256,257,1024,32749,MAX):
                    for x in (m-1,m,m+1,2*m-1,(2*m)&MAX,(2*m+1)&MAX,br.getrandbits(64)):
                        bedges.add((n,x,a))
                        bedges.add((n,x,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(bedges)))
        print("STC_S177_OFFSET_EDGES",json.dumps({"targeted":len(bedges),"total_unique":len(rows50)}),flush=True)
        trng=random.Random(168)
        terminal_edges=set()
        for k in range(1,64):
            m=1<<k
            for n in (256,257,1024,32749,1<<20,MAX):
                for da in (-1,0,1):
                    a=m//n+da
                    if 0<a<m:
                        for x in (0,1,m-1,m,(m+1)&MAX,trng.getrandbits(64)):
                            terminal_edges.add((n,x,a))
                            terminal_edges.add((n,x,(-a)&MAX))
        rows50=list(dict.fromkeys(rows50+sorted(terminal_edges)))
        print("STC_S177_TERMINAL_PRODUCT_EDGES",json.dumps({"targeted":len(terminal_edges),"total_unique":len(rows50)}),flush=True)
        # Guard transition, effective period, sparse magnitudes, and every tail.
        vr=random.Random(1690)
        vector_edges={(n,vr.getrandbits(64),(odd<<shift)&MAX)
                      for n in (255,256,257,1024,8192,20000,32749,32768,32769,MAX)
                      for shift in range(64) for odd in (3,5,0x7fffffff,0x100000001,-3)}
        for n in tuple(range(248,272))+tuple(range(32752,32777)):
            for a in (22,MAX-2,1<<32,(1<<32)-1,(1<<62)+3,(1<<32)+1,3<<60,0x9e3779b97f4a7c15):
                vector_edges.add((n,vr.getrandbits(64),a))
                vector_edges.add((n,vr.getrandbits(64),(-a)&MAX))
        vector_edges.update((vr.randrange(256,32769),vr.getrandbits(64),vr.getrandbits(64)) for _ in range(2000))
        # Direct exits and signed magnitude normalization, including INT64_MIN.
        er=random.Random(171)
        exit_edges={(n,er.getrandbits(64),a&MAX) for n in (0,1,2,3,4,11,12,127,255,256,257,32768,32769,MAX) for a in (0,1,-1,1<<63,-3,22,0x9e3779b97f4a7c15,*[1<<b for b in range(64)],*[-(1<<b) for b in range(64)])}
        rows50=list(dict.fromkeys(rows50+sorted(vector_edges|exit_edges)))
        print("STC_S177_EXIT_EDGES",json.dumps({"targeted":len(exit_edges),"total_unique":len(rows50)}),flush=True)
        print("STC_S177_VECTOR_EDGES",json.dumps({"targeted":len(vector_edges),"total_unique":len(rows50)}),flush=True)
        for row in rows50:
            want=prog_oracle(*row)
            assert execute(exe50,pack(*row))==("EXECUTED",pack(want)),row
            keep=tuple(rng50.getrandbits(64) for _ in range(4))
            assert execute(live_exe50,pack(*row,*keep))==("EXECUTED",pack(want^0x0123456789abcdef,*keep)),row
            checks50+=1
        for bad in ([(11,0)]*2+[(50,0),(9,0),(1,0),(10,0)],[(11,0)]*3+[(50,1),(9,0),(1,0),(10,0)],[(11,0)]*3+[(51,0),(9,0),(1,0),(10,0)]):
            st,out=run(native/"emitter",ir_program(bad));assert st!=0 and not out
        print("STC_S177_XORPROG_ACCEPT",json.dumps({"oracle":checks50,"live_homes_and_stack":checks50,"invalid_ir":3,"block_bytes":len(block50),"block_sha256":digest(block50),"emitter_sha256":digest((native/"emitter").read_bytes())}),flush=True)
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
        assert elf.count(block50)==1 and wideblock50 not in elf
        assert run(s171/"emitter",wide_ir)==(0,elf)
        assert digest(elf)=="3cccde623322456c59e5fa132fdb885e2c90c0e0e14895c827106cba1429238f"
        software_target=t/"software-floor";st,div_elf=run(regparity/"emitter",reg_ir);assert st==0
        assert digest(div_elf)=="970b7c677bb1f4d68d6209b64f44f232dd6caea08bde1a9d237c5796be92d13b"
        put(software_target,div_elf)
        target=t/"floor";put(target,elf)
        st,old164_elf=run(s164/"emitter",wide_ir);assert st==0
        assert digest(old164_elf)=="0baaf4d9878a83ad2c2e98fd8506b24c353b2456cf8ec34daba6e74d47e7def1"
        old164_target=t/"s164-floor";put(old164_target,old164_elf)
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
        print("STC_S177_PERIOD_ACCEPT",json.dumps({"checks":period_checks}),flush=True)
        mutants=[b"",guard+b"\0",guard+b"\xff"*1000]
        mutants.extend(guard[:i] for i in range(len(guard)))
        for i in range(len(guard)):
            x=bytearray(guard);x[i]^=1;mutants.append(bytes(x))
        for raw in mutants:assert run(stage,raw)==(0,raw),("fallback",len(raw))
        # Preserve the accepted array/GF2 passes. No benchmark input specialization.
        stagepaths={}
        for label,filename in (("driver","driver_bootstrap_xor_floor.stc"),("emitter","emit_bootstrap_xorprog_selective_pipe.stc"),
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
        print("STC_S177_ACCEPT",json.dumps({"oracle":tests,"brute":brutes,"fallback_exact":len(mutants),"changed":changed,
            "unchanged":unchanged,"frozen_checks":frozen_checks,"collateral_changed_elf":collateral,"collateral_baseline_output_checks":collateral_checks,"gf2":15,"candidate_sha256":digest(elf),"candidate_bytes":len(elf),
            "source_exact_sha":os.environ["EXPECTED"],"production":False}),flush=True)
        # Reuse the accepted S138 benchmark emitter. Actual candidate IR
        # instrumented after five inputs; all machine code native STC.
        controlnames=(LEX,P107,"emit_bootstrap_xorprog_leaf_clock.stc")
        controltimer=build(s164,t/"s164-clock-bootstrap",controlnames)
        controltimer=build(controltimer,t/"s164-clock-native",controlnames)
        controltimer=exact_rebuild(controltimer,t/"s164-clock-fixed",controlnames)
        assert digest((controltimer/"emitter").read_bytes())=="4a4ccf6ac5611dcf352ad450d69db7921ab3da70289109476aa92a9021a6dcef"
        ctl166names=(LEX,P107,"emit_bootstrap_xorprog_prod1_clock.stc")
        ctl166timer=build(s166,t/"s166-clock-bootstrap",ctl166names)
        ctl166timer=build(ctl166timer,t/"s166-clock-native",ctl166names)
        ctl166timer=exact_rebuild(ctl166timer,t/"s166-clock-fixed",ctl166names)
        assert digest((ctl166timer/"emitter").read_bytes())=="1a786560f089839bcd8bb212d3dbb7d2e7501cb4dd71afb6dbc631e8d82e71b3"
        ctl167names=(LEX,P107,"emit_bootstrap_xorprog_bqone_clock.stc")
        ctl167timer=build(s167,t/"s167-clock-bootstrap",ctl167names)
        ctl167timer=build(ctl167timer,t/"s167-clock-native",ctl167names)
        ctl167timer=exact_rebuild(ctl167timer,t/"s167-clock-fixed",ctl167names)
        assert digest((ctl167timer/"emitter").read_bytes())=="6c683c45f7e17d6f0cd50fed9619a19b135edd9b551c042369ed782a88ef53b7"
        ctl168names=(LEX,P107,"emit_bootstrap_xorprog_prodterm_clock.stc")
        ctl168timer=build(s168,t/"s168-clock-bootstrap",ctl168names)
        ctl168timer=build(ctl168timer,t/"s168-clock-native",ctl168names)
        ctl168timer=exact_rebuild(ctl168timer,t/"s168-clock-fixed",ctl168names)
        assert digest((ctl168timer/"emitter").read_bytes())=="be11c1ad12039779313147b0a20421e856bdacb74d5c60178bf769bf0030c7eb"
        ctl169names=(LEX,P107,"emit_bootstrap_xorprog_sse2wide_clock.stc")
        ctl169timer=build(s169,t/"s169-clock-bootstrap",ctl169names)
        ctl169timer=build(ctl169timer,t/"s169-clock-native",ctl169names)
        ctl169timer=exact_rebuild(ctl169timer,t/"s169-clock-fixed",ctl169names)
        assert digest((ctl169timer/"emitter").read_bytes())=="dc926ac4cc084d8f9040f9feb81324e0ea289ba61ed18421acf3ae16dcba47d2"
        ctl171names=(LEX,P107,"emit_bootstrap_xorprog_shortexit_clock.stc")
        ctl171timer=build(s171,t/"s171-clock-bootstrap",ctl171names)
        ctl171timer=build(ctl171timer,t/"s171-clock-native",ctl171names)
        ctl171timer=exact_rebuild(ctl171timer,t/"s171-clock-fixed",ctl171names)
        assert digest((ctl171timer/"emitter").read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
        names=(LEX,P107,"emit_bootstrap_xorprog_selective_clock.stc")
        timer=build(native,t/"clock-bootstrap",names)
        timer=build(timer,t/"clock-native",names)
        timer=exact_rebuild(timer,t/"clock-fixed",names)
        timer=exact_rebuild(timer,t/"clock-fixed2",names)
        print("STC_S177_CLOCK",json.dumps({"emitter_sha256":digest((timer/"emitter").read_bytes())}),flush=True)
        def split_ir(raw):
            assert isinstance(raw,bytes) and len(raw)%8==0,("IR input",type(raw).__name__)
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
        st,plain=run(controltimer/"emitter",wide_ir);assert st==0 and plain==old164_elf
        st,old164_body_elf=run(controltimer/"emitter",timed_ir(wide_ir,5));assert st==0
        assert digest(old164_body_elf)=="a29f605a4c7439bf03fea17d0ba9bffbb0fb7a36edd71f763978f3c96d83ce3e"
        old164_body=t/"s164-body";put(old164_body,old164_body_elf)
        st,old166_elf=run(s166/"emitter",wide_ir);assert st==0
        assert digest(old166_elf)=="d353d03b7a9f14aa65b0ce1e47f214e506598ace63730dbfe379f56743e85178"
        old166block=bytes.fromhex("59585a4883fa017709480f42c2e9960000004885c9750cf6c201480f44c1e9850000004889ce48f7de4889cf4885c9480f48fe488d77ff4885f775724839cf740b488d72ff480faff14801f0488d77ff4821c6f6c201750231f6480fbccf48d3e8488d7c10ff48ffc84889fa48d1ea83e20140f6c701488d3c1748f7d2488d5202480f45fa4889c248d1ea83e201a801488d041048f7d2488d5202480f45c24831f848d3e04831f050e9b902000053415041514152415341544155415641574989d44989c54989ce31db4981fc000100000f838f0000004983fc0c72754c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f841b0200004c31eb83f9010f840f0200004c31c383f9020f84030200004831d3e9fb0100004c31eb4d01f549ffcc0f8576ffffffe9e70100004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f84590100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9b90000004983f80175184d39cb0f82000100004c89d831d249f7f131c6e9f10000004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275264c39c80f828a0000004889c74c29cf4c39cf73124989fb49c7c0010000004d89d1e964ffffff49f7f14989c04989d34c89cf4d89d14989fae947ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae9f1feffff40f6c60174034c31fb4d01ff4985cf0f85a7feffff4889d8415f415e415d415c415b415a415941585b50900f1f040090")
        assert digest(old166block)=="9bc4636d5ac8e5f0fd816068295e8bca3f3950a7526751635a391c3ef413320a" and old166_elf.count(old166block)==1
        old166_target=t/"s166-floor";put(old166_target,old166_elf)
        st,plain=run(ctl166timer/"emitter",wide_ir);assert st==0 and plain==old166_elf
        st,old166_body_elf=run(ctl166timer/"emitter",timed_ir(wide_ir,5));assert st==0
        assert digest(old166_body_elf)=="342318950499598558f5698cb8cd86470bab794718505db64ea6303e99a2d75a"
        assert old166_body_elf.count(old166block)==1
        assert old166_body_elf.count(bytes.fromhex("b8e4000000bf04000000"))==2
        old166_body=t/"s166-body";put(old166_body,old166_body_elf)
        st,old167_elf=run(s167/"emitter",wide_ir);assert st==0
        assert digest(old167_elf)=="fffa684ba3c84b2bbd8630810af857b569e601c9149180039cba4c995cf234e8"
        old167block=bytes.fromhex("59585a4883fa017709480f42c2e9960000004885c9750cf6c201480f44c1e9850000004889ce48f7de4889cf4885c9480f48fe488d77ff4885f775724839cf740b488d72ff480faff14801f0488d77ff4821c6f6c201750231f6480fbccf48d3e8488d7c10ff48ffc84889fa48d1ea83e20140f6c701488d3c1748f7d2488d5202480f45fa4889c248d1ea83e201a801488d041048f7d2488d5202480f45c24831f848d3e04831f050e9cc02000053415041514152415341544155415641574989d44989c54989ce31db4981fc000100000f838f0000004983fc0c72754c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f842e0200004c31eb83f9010f84220200004c31c383f9020f84160200004831d3e90e0200004c31eb4d01f549ffcc0f8576ffffffe9fa0100004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f846c0100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9cc0000004983f80175184d39cb0f82130100004c89d831d249f7f131c6e9040100004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72234c89d84c29c84c39c873084989c34431c6eb104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275264c39c80f828a0000004889c74c29cf4c39cf73124989fb49c7c0010000004d89d1e951ffffff49f7f14989c04989d34c89cf4d89d14989fae934ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae9defeffff40f6c60174034c31fb4d01ff4985cf0f8594feffff4889d8415f415e415d415c415b415a415941585b50900f1f0400900f1f440000")
        assert digest(old167block)=="b41b53d9f4f697a446826d2a5092c159a6d3a7d38f6021dca00781252291afe0" and old167_elf.count(old167block)==1
        old167_target=t/"s167-floor";put(old167_target,old167_elf)
        st,plain=run(ctl167timer/"emitter",wide_ir);assert st==0 and plain==old167_elf
        st,old167_body_elf=run(ctl167timer/"emitter",timed_ir(wide_ir,5));assert st==0
        assert digest(old167_body_elf)=="cd02592ee91db2663a9e1228a177d587197c6ff94e18973cfc0de17aec49f93b"
        assert old167_body_elf.count(old167block)==1
        assert old167_body_elf.count(bytes.fromhex("b8e4000000bf04000000"))==2
        old167_body=t/"s167-body";put(old167_body,old167_body_elf)
        st,old168_elf=run(s168/"emitter",wide_ir);assert st==0
        assert digest(old168_elf)=="1de5881dc41c44c04b5ad4b2d7e0fbcba91ed49b3061fe686e51335d238855d7"
        old168block=bytes.fromhex("59585a4883fa017709480f42c2e9960000004885c9750cf6c201480f44c1e9850000004889ce48f7de4889cf4885c9480f48fe488d77ff4885f775724839cf740b488d72ff480faff14801f0488d77ff4821c6f6c201750231f6480fbccf48d3e8488d7c10ff48ffc84889fa48d1ea83e20140f6c701488d3c1748f7d2488d5202480f45fa4889c248d1ea83e201a801488d041048f7d2488d5202480f45c24831f848d3e04831f050e9cb02000053415041514152415341544155415641574989d44989c54989ce31db4981fc000100000f838f0000004983fc0c72754c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f842d0200004c31eb83f9010f84210200004c31c383f9020f84150200004831d3e90d0200004c31eb4d01f549ffcc0f8576ffffffe9f90100004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f846b0100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9cb0000004983f80175184d39cb0f82120100004c89d831d249f7f131c6e9030100004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72234c89d84c29c84c39c873084989c34431c6eb104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275254c39c80f82890000004889c74c29cf4c39cf73114c39d772794889f831d249f7f231c6eb6d49f7f14989c04989d34c89cf4d89d14989fae935ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae9dffeffff40f6c60174034c31fb4d01ff4985cf0f8595feffff4889d8415f415e415d415c415b415a415941585b50900f1f0400900f1f04006690")
        assert digest(old168block)=="dba2a49d9e07465763f63fc3dca3267cd2de2994f8cefe7d6377262abe249632" and old168_elf.count(old168block)==1
        old168_target=t/"s168-floor";put(old168_target,old168_elf)
        st,plain=run(ctl168timer/"emitter",wide_ir);assert st==0 and plain==old168_elf
        st,old168_body_elf=run(ctl168timer/"emitter",timed_ir(wide_ir,5));assert st==0
        assert digest(old168_body_elf)=="663c629963bdf69f6f37914f8ae0967db55e014732c1432b701573f0e98eb130"
        assert old168_body_elf.count(old168block)==1
        assert old168_body_elf.count(bytes.fromhex("b8e4000000bf04000000"))==2
        old168_body=t/"s168-body";put(old168_body,old168_body_elf)
        st,old169_elf=run(s169/"emitter",wide_ir);assert st==0
        assert digest(old169_elf)=="cc3fe9c9aaf088cfaab5572dbbb7fd86684ee9db913f5e2a3c90a5f23dd6d10f"
        old169block=bytes.fromhex("59585a4883fa017709480f42c2e9960000004885c9750cf6c201480f44c1e9850000004889ce48f7de4889cf4885c9480f48fe488d77ff4885f775724839cf740b488d72ff480faff14801f0488d77ff4821c6f6c201750231f6480fbccf48d3e8488d7c10ff48ffc84889fa48d1ea83e20140f6c701488d3c1748f7d2488d5202480f45fa4889c248d1ea83e201a801488d041048f7d2488d5202480f45c24831f848d3e04831f050e91603000053415041514152415341544155415641574989d44989c54989ce31db4981fc0001000072424981fc0080000077394c89f048f7d84d85f6490f49c6480fbcc848d3e84889c748c1e820741c488d77ff4821f7488d77ff4821f7488d77ff4821f77405e9bb0200004981fc000100000f838f0000004983fc0c72754c89e183e10349c1ec024f8d4435004f8d0c364b8d540d004b8d3c084d01c94531d24531db31c04c31eb4d31c24931d34831f84d01cd4d01c84c01ca4c01cf49ffcc75e34c31d34931c34c31db85c90f842d0200004c31eb83f9010f84210200004c31c383f9020f84150200004831d3e90d0200004c31eb4d01f549ffcc0f8576ffffffe9f90100004d85f6790f498d4424ff490fafc64901c549f7de48c7c1ffffffff498d4424ff49f7e64c01e84883d200751a4c31e8480fbdc848c7c2ffffffff48d3e24801d248f7d24889d14d89f749f7df4d21f741f6c4017409498d5fff4c21ebeb1541f6c402490f45df4c89e048f7d84c21e04c0faff841f6c401740c4889c848f7d04c21e84831c34985cf0f846b0100004d89e04d89f9498d47ff4d89f24921c24d89eb4921c331f64c89e748d1ef4d85fe480f45f731ff4d85fd490f45fc31fee9cb0000004983f80175184d39cb0f82120100004c89d831d249f7f131c6e9030100004c89d031d249f7f14989d24c89c748d1ef21f831c64d39cb72234c89d84c29c84c39c873084989c34431c6eb104c89d831d249f7f14989d34421c031c64c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004885d275254c39c80f82890000004889c74c29cf4c39cf73114c39d772794889f831d249f7f231c6eb6d49f7f14989c04989d34c89cf4d89d14989fae935ffffff4c89c84c29d04939c276174989c24c89c848ffc84c29d84989c34c89c748d1ef31fe4c89d049f7e04c01d84883d2004d8d59ff4921c351490fbcc9480fadd0594885c074114989c04c89cf4d89d14989fae9dffeffff40f6c60174034c31fb4d01ff4985cf0f8595feffff4889d8415f415e415d415c415b415a415941585b50900f1f0400900f1f04006690e93f0100004881ec90000000f30f7f0424f30f7f4c2410f30f7f542420f30f7f5c2430f30f7f642440f30f7f6c2450f30f7f742460f30f7f7c2470f3440f7f84248000000066490f6ec54b8d44350066480f6ec8660f6cc14b8d0436664c0f6ec066450f6cc0660f6fc866410fd4c8660f6fd166410fd4d0660f6fda66410fd4d866410f73f0024c89e183e10749c1ec03660fefe4660fefed660feff6660fefff660fefe066410fd4c0660fefe966410fd4c8660feff266410fd4d0660feffb66410fd4d849ffcc75d7660fefe5660fefe6660fefe766490f7ec5660f6fc4660f73d808660fefc466480f7ec3f30f6f0424f30f6f4c2410f30f6f542420f30f6f5c2430f30f6f642440f30f6f6c2450f30f6f742460f30f6f7c2470f3440f6f8424800000004881c49000000085c90f84aafeffff4c31eb4d01f5ffc975f6e99bfeffff90")
        assert digest(old169block)=="512f4316fd1f44a2a5d52add0cce12a5e786276908b6d17b02bd286d5b1d5386" and old169_elf.count(old169block)==1
        old169_target=t/"s169-floor";put(old169_target,old169_elf)
        st,plain=run(ctl169timer/"emitter",wide_ir);assert st==0 and plain==old169_elf
        st,old169_body_elf=run(ctl169timer/"emitter",timed_ir(wide_ir,5));assert st==0
        assert digest(old169_body_elf)=="659f9cc9593a03499ca5d5ba985010b45fc80ae478629648a9369a670e152240"
        assert old169_body_elf.count(old169block)==1
        assert old169_body_elf.count(bytes.fromhex("b8e4000000bf04000000"))==2
        old169_body=t/"s169-body";put(old169_body,old169_body_elf)
        st,old171_elf=run(s171/"emitter",wide_ir);assert st==0
        assert digest(old171_elf)=="3cccde623322456c59e5fa132fdb885e2c90c0e0e14895c827106cba1429238f"
        old171_target=t/"s171-floor";put(old171_target,old171_elf)
        st,plain=run(ctl171timer/"emitter",wide_ir);assert st==0 and plain==old171_elf
        st,old171_body_elf=run(ctl171timer/"emitter",timed_ir(wide_ir,5));assert st==0
        assert digest(old171_body_elf)=="bb032f617b7bb85ade5485541476d096bef07fa266da0317dea6ae7d3a6becce"
        assert wide_body==old171_body_elf
        old171_body=t/"s171-body";put(old171_body,old171_body_elf)
        # Separate cold-inclusive timing of real repeated ELF (not frozen workload).
        assert isinstance(repeated_ir,bytes)
        rep_marked=timed_ir(repeated_ir,4)
        st,rep_body=run(timer/"emitter",rep_marked);assert st==0 and rep_body.count(wideblock50)==1
        st,oldrep_body=run(ctl171timer/"emitter",rep_marked);assert st==0 and oldrep_body.count(block50)==1
        rep_paths={"stc":t/"s177-repeat-body","s171":t/"s171-repeat-body"}
        put(rep_paths["stc"],rep_body);put(rep_paths["s171"],oldrep_body)
        pr=random.Random(177)
        for n in (1024,20000,32749):
            for calls in (1,32,64,128,512,1000):
                x=0x123456789abcdef;a=0x9e3779b97f4a7c15;want=0
                for j in range(calls):want^=prog_oracle(n,(x+j)&MAX,a)
                data=pack(n,x,a,calls);expected=pack(want)
                samples={k:[] for k in rep_paths}
                for j in range(36):
                    order=list(rep_paths);pr.shuffle(order)
                    for k in order:
                        v=measured(rep_paths[k],data,expected)
                        if j>=5:samples[k].append(v)
                print("STC_S177_REPEAT_TIMING",json.dumps({"n":n,"calls":calls,"raw_total_ns":samples,"median_per_call_ns":{k:statistics.median(v)/calls for k,v in samples.items()},"speedup":statistics.median(samples["s171"])/statistics.median(samples["stc"]),"frozen":False}),flush=True)
        print("STC_S177_S171_CONTROL",json.dumps({"elf":digest(old171_elf),"body":digest(old171_body_elf),"emitter":digest((s171/"emitter").read_bytes()),"clock":digest((ctl171timer/"emitter").read_bytes())}),flush=True)
        print("STC_S177_S169_CONTROL",json.dumps({"s169_elf":digest(old169_elf),"s169_body":digest(old169_body_elf),"s169_emitter":digest((s169/"emitter").read_bytes()),"s169_clock":digest((ctl169timer/"emitter").read_bytes())}),flush=True)
        print("STC_S177_S168_CONTROL",json.dumps({"s168_elf":digest(old168_elf),"s168_body":digest(old168_body_elf),"s168_emitter":digest((s168/"emitter").read_bytes()),"s168_clock":digest((ctl168timer/"emitter").read_bytes())}),flush=True)
        print("STC_S177_S167_CONTROL",json.dumps({"s167_elf":digest(old167_elf),"s167_body":digest(old167_body_elf),"s167_emitter":digest((s167/"emitter").read_bytes()),"s167_clock":digest((ctl167timer/"emitter").read_bytes())}),flush=True)
        print("STC_S177_CONTROL",json.dumps({"s164_elf":digest(old164_elf),"s164_body":digest(old164_body_elf),"s166_elf":digest(old166_elf),"s166_body":digest(old166_body_elf),"s166_emitter":digest((s166/"emitter").read_bytes())}),flush=True)
        assert wide_body.count(bytes.fromhex("b8e4000000bf04000000"))==2
        print("STC_S177_WIDE_BINDING",json.dumps({"software_ir_ops":222,"wide_ir_ops":25,
            "software_elf_sha256":digest(software_target.read_bytes()),"wide_elf_sha256":digest(elf),
            "wide_body_sha256":digest(wide_body),"software_body_sha256":digest(software_body.read_bytes())}),flush=True)
        old=t/"old-s131";put(old,compile_stc(baseline,fixture("scheduled").encode()))
        launcher=t/"launcher";subprocess.run([os.environ["CC"],"-std=c17","-O2",ROOT/"launch_s171.c","-o",launcher],check=True)
        rivals=("gcc","clang","g++","clang++","rustc")
        def stats(a):
            s=sorted(a);m=statistics.median(s)
            return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
        def goal(s):
            k=min(rivals,key=lambda k:s[k]["median_ns"]);a=s["stc"]["median_ns"];b=s[k]["median_ns"]
            return {"fastest":k,"stc_ns":a,"rival_ns":b,"speedup":b/a,"fivefold":5*a<=b}
        cpu=next((x.split(":",1)[1].strip() for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if x.startswith("model name")),"unknown")
        for name in ("large22","largegold","largeneg","scheduled","scheduled_zero","scheduled_one","scheduled_negative","scheduled_pow2","scheduled_negpow2"):
            idx=NAMES.index(name);paths={"stc":target,"s164":old164_target,"s166":old166_target,"s167":old167_target,"s168":old168_target,"s169":old169_target,"s171":old171_target};bodies={"stc":body,"s164":old164_body,"s166":old166_body,"s167":old167_body,"s168":old168_body,"s169":old169_body,"s171":old171_body};meta={}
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
            print("STC_S177_PROVENANCE",json.dumps({"name":name,"cpu":cpu,"rivals":meta,"source_exact_sha":os.environ["EXPECTED"]}),flush=True)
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
                print("STC_S177_SCORE",json.dumps({"name":name,"n":str(words[0]),"cpu":cpu,"position":pos,
                    "body":bs,"process":wall,"native_process":ns,"body_goal":goal(bs),"process_goal":goal(wall),"native_goal":goal(ns),
                    "s164_over_stc_body":bs["s164"]["median_ns"]/bs["stc"]["median_ns"],"s164_over_stc_native":ns["s164"]["median_ns"]/ns["stc"]["median_ns"],
                    "s166_over_stc_body":bs["s166"]["median_ns"]/bs["stc"]["median_ns"],"s166_over_stc_native":ns["s166"]["median_ns"]/ns["stc"]["median_ns"],
                    "s167_over_stc_body":bs["s167"]["median_ns"]/bs["stc"]["median_ns"],"s167_over_stc_native":ns["s167"]["median_ns"]/ns["stc"]["median_ns"],
                    "s168_over_stc_body":bs["s168"]["median_ns"]/bs["stc"]["median_ns"],"s168_over_stc_native":ns["s168"]["median_ns"]/ns["stc"]["median_ns"],
                    "s169_over_stc_body":bs["s169"]["median_ns"]/bs["stc"]["median_ns"],"s169_over_stc_native":ns["s169"]["median_ns"]/ns["stc"]["median_ns"],
                    "s171_over_stc_body":bs["s171"]["median_ns"]/bs["stc"]["median_ns"],"s171_over_stc_native":ns["s171"]["median_ns"]/ns["stc"]["median_ns"],
                    "s131_wall_separate_5":stats(old_samples),"s131_over_stc_wall":statistics.median(old_samples)/wall["stc"]["median_ns"]}),flush=True)
if __name__=="__main__":
    if sys.argv[1:]==["--pin-preflight"]:pin_preflight()
    else:main()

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
        import math,statistics,re
        from test_v108 import step,apply,compose
        # Bootstrap exact historical S171 clock/ordinary emitters from S131.
        ordinary_names=(LEX,P107,"emit_bootstrap_xorprog_shortexit.stc")
        plain=build(native,t/"s171-plain-bootstrap",ordinary_names)
        plain=build(plain,t/"s171-plain-native",ordinary_names)
        plain=exact_rebuild(plain,t/"s171-plain-fixed",ordinary_names)
        assert digest((plain/"emitter").read_bytes())=="9602c95a72f2590c792d6b5eac3877368ed470dad17f0138640a59f71b59aa31"
        clock_names=(LEX,P107,"emit_bootstrap_xorprog_shortexit_clock.stc")
        timer=build(plain,t/"s171-clock-bootstrap",clock_names)
        timer=build(timer,t/"s171-clock-native",clock_names)
        timer=exact_rebuild(timer,t/"s171-clock-fixed",clock_names)
        assert digest((timer/"emitter").read_bytes())=="12f80b94d0dce8f9462fdf73dde6422335dc4a2ebdbf00ad8d0326c22c04d72f"
        def timed_ir(raw):
            assert isinstance(raw,bytes) and len(raw)%8==0
            words=list(struct.unpack("<"+"Q"*(len(raw)//8),raw))
            na=words[0];pos=na+2;nf=words[na+1];prefix=words[:pos]
            assert nf==0 and words[pos]==0
            ops=list(zip(words[pos+2::2],words[pos+3::2]))
            assert len(ops)==words[pos+1]
            assert ops[-3:]==[(9,0),(1,0),(10,0)]
            assert all(ops[2*k:2*k+2]==[(11,0),(7,k)] for k in range(3))
            begin=6;stop=len(ops)-3
            assert begin<stop and all(op!=11 for op,v in ops[begin:])
            new=[]
            for j,(op,v) in enumerate(ops):
                if j==begin:new.append((41,0))
                if j==stop:new.append((42,0))
                if op in (15,16):
                    assert begin<=v<stop,(j,v,begin,stop)
                    v+=1
                new.append((op,v))
                if j==stop:new.extend(((43,0),(9,0)))
            return pack(*prefix,0,len(new),*(v for pair in new for v in pair))
        # Independent assembly reproduction, and exact pure-STC backend fixed points.
        oldplain,oldtimer=plain,timer
        names=(LEX,P107,"emit_bootstrap_gf2_pclmul.stc")
        plain=build(oldplain,t/"s214-bootstrap",names)
        plain=build(plain,t/"s214-native",names)
        plain=exact_rebuild(plain,t/"s214-fixed",names)
        names=(LEX,P107,"emit_bootstrap_gf2_pclmul_clock.stc")
        timer=build(plain,t/"s214-clock-bootstrap",names)
        timer=build(timer,t/"s214-clock-native",names)
        timer=exact_rebuild(timer,t/"s214-clock-fixed",names)
        pipe=compile_stc(plain,source("emit_bootstrap_gf2_pclmul_pipe.stc"))
        assert pipe==compile_stc(oldplain,source("emit_bootstrap_gf2_pclmul_pipe.stc"))
        expected=("e3b5e5ee0bf96a79e52b5b99cad8128852c034f333ff8c440902c2bf18083a1a","25dd8257061695f99d26178c4a800a53f3a64dcf908a0188149829c39cc816c0")
        blocks=[]
        for mode,size,pin in zip((0,1),(272,72),expected):
            obj=t/f"mul-{mode}.o";binary=t/f"mul-{mode}.bin"
            subprocess.run(["gcc","-c",f"-Wa,--defsym,FORCE_SCALAR={mode}",ROOT/"s214_mul.S","-o",obj],check=True)
            subprocess.run(["objcopy","-O","binary","-j",".text",obj,binary],check=True)
            data=binary.read_bytes();assert len(data)==size and digest(data)==pin
            assert "There are no relocations" in subprocess.check_output(["readelf","-r",obj],text=True)
            blocks.append(data)
        for name in ("emit_bootstrap_gf2_pclmul.stc","emit_bootstrap_gf2_pclmul_pipe.stc","emit_bootstrap_gf2_pclmul_clock.stc"):
            matches=re.findall(rb"if op==53\nif v==0\n((?:write64 [0-9]+\n)+)else\n((?:write64 [0-9]+\n)+)end\nend",source(name))
            assert len(matches)==1
            for m,v in zip(matches[0],blocks):assert b"".join(int(line.split()[1]).to_bytes(8,"little") for line in m.splitlines())==v
        def program(ops):
            return pack(0,0,0,len(ops),*(v for pair in ops for v in pair))
        def decode(raw):
            w=struct.unpack("<"+"Q"*(len(raw)//8),raw)
            assert w[:3]==(0,0,0) and len(w)==4+2*w[3]
            return list(zip(w[4::2],w[5::2]))
        def ir_mul(mode):
            return program([(11,0),(11,0),(53,mode),(9,0),(1,0),(10,0)])
        for ops in ([(53,0),(9,0),(1,0),(10,0)],[(11,0),(53,0),(9,0),(1,0),(10,0)],[(11,0),(11,0),(53,2),(9,0),(1,0),(10,0)]):
            for tool in (plain,timer):
                assert run(tool/"emitter",program(ops))==(65,b"")
        assert run(oldplain/"emitter",ir_mul(0))==(65,b"")
        for ops in ([(11,0),(11,0),(11,0),(50,0),(9,0),(1,0),(10,0)],[(1,12345),(9,0),(1,0),(10,0)]):
            ir=program(ops)
            assert run(plain/"emitter",ir)==run(oldplain/"emitter",ir)
        mul_paths=[]
        for mode in (0,1):
            st,elf=run(plain/"emitter",ir_mul(mode));assert st==0 and elf.count(blocks[mode])==1
            assert run(timer/"emitter",ir_mul(mode))==(0,elf)
            path=t/f"native-mul-{mode}";put(path,elf);mul_paths.append(path)
        def independent_mul(a,b):
            z=0
            while b:
                v=b&-b;z^=a<<(v.bit_length()-1);b^=v
            while z.bit_length()>64:z^=((1<<64)|0x13ed4a358913201)<<(z.bit_length()-65)
            return z
        r=random.Random(209)
        pairs=[(r.getrandbits(64),r.getrandbits(64)) for _ in range(8192)]
        for a,b in pairs:
            want=pack(independent_mul(a,b))
            for p in mul_paths:assert execute(p,pack(a,b))==("EXECUTED",want)
        # Obtain the exact scalar multiply loop IR from a separately parsed STC fragment.
        # No unrestricted rewrite: one matching block, scratch locals dead after replacement.
        source0=source("gf2_s213_fuse3.stc")
        head=source0[:source0.index(b"if i<n\n")]
        start=source0.index(b"set a=factor\nset b=p\nset product=0\n")
        end=source0.index(b"set factor=product\n",start)+len(b"set factor=product\n")
        fragment=head+source0[start:end]+b"write64 factor\nexit 0\n"
        st,raw=parser(plain,fragment);assert st==0
        ref=decode(raw)
        first=ref.index((7,17))+1
        assert ref[-4:]==[(6,14),(9,0),(1,0),(10,0)]
        last=len(ref)-4
        def normalized(ops,lo,hi):
            out=[]
            for op,v in ops[lo:hi]:
                if op in (15,16):
                    if not lo<=v<=hi:return None
                    v-=lo
                out.append((op,v))
            return out
        pattern=normalized(ref,first,last);assert pattern
        def rewrite(raw,mode):
            ops=decode(raw)
            matches=[i for i in range(len(ops)-len(pattern)+1) if normalized(ops,i,i+len(pattern))==pattern]
            if len(matches)!=1:return None
            lo=matches[0];hi=lo+len(pattern)
            replacement=[(6,14),(6,11),(53,mode),(8,14)]
            delta=len(replacement)-(hi-lo)
            def move(pair):
                op,v=pair
                if op in (15,16):
                    if lo<v<hi:raise ValueError("external edge into replaced loop")
                    if v>=hi:v+=delta
                return op,v
            try:return program([move(p) for p in ops[:lo]]+replacement+[move(p) for p in ops[hi:]])
            except ValueError:return None
        variants={"seq3":"gf2_s213_seq3.stc","scalar4u":"gf2_s213_fuse4u.stc"}
        for n in ("fuse3","fuse4","fuse4u"):
            for m in (0,1):variants[n+("_hw" if m==0 else "_fallback")]=(f"gf2_s213_{n}.stc",m)
        paths={};ordinary={}
        def measured(path,data,want):
            result=subprocess.run([path],input=data,capture_output=True,timeout=12)
            assert result.returncode==0 and not result.stderr and len(result.stdout)==16 and result.stdout[:8]==want,(path,result.returncode,result.stdout.hex(),want.hex())
            ns=struct.unpack_from("<Q",result.stdout,8)[0];assert 0<ns<10**10
            return ns
        for label,spec in variants.items():
            name=spec if isinstance(spec,str) else spec[0]
            st,ir=parser(plain,source(name));assert st==0
            if not isinstance(spec,str):
                mode=spec[1]
                bad=decode(ir)
                # Change the known multiply block only; reject any nonmatch, rather than silently accepting.
                # Locate the exact normalized pattern for an unambiguous mutation.
                idx=next(i for i in range(len(bad)-len(pattern)+1) if normalized(bad,i,i+len(pattern))==pattern)
                pos=next(i for i in range(idx,idx+len(pattern)) if bad[i]==(1,0x13ed4a358913201))
                bad[pos]=(1,0x13ed4a358913200)
                assert rewrite(program(bad),mode) is None
                ir=rewrite(ir,mode);assert ir is not None
            st,elf=run(plain/"emitter",ir);assert st==0
            assert run(timer/"emitter",ir)==(0,elf)
            if not isinstance(spec,str):assert elf.count(blocks[spec[1]])==1
            path=t/label;put(path,elf);ordinary[label]=path
            st,marked=run(timer/"emitter",timed_ir(ir));assert st==0
            if not isinstance(spec,str):assert marked.count(blocks[spec[1]])==1
            path=t/(label+"-body");put(path,marked);paths[label]=path
            print("STC_S214_ELF",json.dumps({"variant":label,"ordinary_sha256":digest(elf),"body_sha256":digest(marked),"bytes":len(elf),"body_bytes":len(marked)}),flush=True)
        pows=powers()
        assert all(gf2_oracle(pows,MAX,1<<j)==1<<j for j in range(64))
        frozen=json.loads(GF2.read_text());assert len(frozen["rows"])==15
        ns=(0,1,8,16,17,255,256,257,1024,32749,1<<20,1<<40,1<<63,MAX-33,MAX-2,MAX-1,MAX,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
        rows=[(n,x) for n in ns for x in (0,1,MAX,*[1<<k for k in range(64)])]+[(r.getrandbits(64),r.getrandbits(64)) for _ in range(2048)]
        assert len(rows)==3321
        for n,x in rows:
            data=pack(n,0,x);want=pack(gf2_oracle(pows,n,x))
            for label,path in ordinary.items():assert execute(path,data)==("EXECUTED",want),(label,n,x)
        # Clock correctness is tested for all original named exponents plus n/i edges.
        clock_rows=[(n,i,r.getrandbits(64)) for n in ns for i in (0,1,n,MAX)]
        for n,i,x in clock_rows:
            data=pack(n,i,x);want=pack(gf2_oracle(pows,max(0,n-i),x))
            for label,path in paths.items():measured(path,data,want)
        flags=next((line.split(":",1)[1].split() for line in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")),[])
        print("STC_S214_ACCEPT",json.dumps({"rows":len(rows),"ordinary_oracle":len(rows)*len(ordinary),"clock_oracle":len(clock_rows)*len(paths),"mul_oracle":len(pairs)*2,"pclmul_cpu":"pclmulqdq" in flags,"forced_fallback":True,"runtime_C":False,"runtime_Python":False,"source":os.environ["EXPECTED"],"production":False}),flush=True)
        # Exact V110 C and Rust bodies with unchanged forward/inverse matrices.
        def inv(x):
            for k in (17,34):x^=(x<<k)&MAX
            for k in (7,14,28,56):x^=x>>k
            for k in (13,26,52):x^=(x<<k)&MAX
            return x
        back=[[inv(1<<i) for i in range(64)]]
        for _ in range(63):back.append(compose(back[-1],back[-1]))
        for a,b in zip(pows,back):
            for j in range(64):assert apply(a,b[j])==1<<j
        c="#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n#include <stdint.h>\n";rs=""
        for name,table in (("FWD",pows),("INV",back)):
            c+=f"static const uint64_t {name}[64][64]={{\n"+",\n".join("{"+",".join(f"UINT64_C(0x{x:016x})" for x in row)+"}" for row in table)+"};\n"
            rs+=f"static {name}:[[u64;64];64]=[\n"+",\n".join("["+",".join(f"0x{x:016x}" for x in row)+"]" for row in table)+"];\n"
        cp=t/"gf2.c";rp=t/"gf2.rs"
        cp.write_text(c+(FROZEN/"gf2_ref.c").read_text())
        rp.write_text(rs+(FROZEN/"gf2_ref.rs").read_text())
        rivals=("gcc","clang","g++","clang++","rustc");meta={}
        for cc in rivals:
            out=t/("rival-"+cc)
            if cc=="rustc":cmd=[cc,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",rp,"-o",out]
            else:cmd=[cc,"-O3","-march=native","-x","c++" if "++" in cc else "c","-std=c++20" if "++" in cc else "-std=c17",cp,"-o",out]
            subprocess.run(cmd,check=True,capture_output=True,timeout=120);paths[cc]=out
            meta[cc]={"argv":list(map(str,cmd)),"sha256":digest(out.read_bytes()),"version":subprocess.check_output([cc,"--version"],text=True).splitlines()[0]}
        cpu=next((s.split(":",1)[1].strip() for s in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if s.startswith("model name")),"unknown")
        print("STC_S214_RIVALS",json.dumps({"cpu":cpu,"meta":meta,"c_sha256":digest(cp.read_bytes()),"rust_sha256":digest(rp.read_bytes()),"frozen_sha256":digest(GF2.read_bytes()),"clock":"raw syscall; reads/writes excluded; fixed STC array/frame initialization precedes begin","production":False}),flush=True)
        def stats(a):
            s=sorted(a);m=statistics.median(s)
            return {"raw_ns":a,"median_ns":m,"p95_ns":s[math.ceil(.95*len(s))-1],"p99_ns":s[math.ceil(.99*len(s))-1],"mad_ns":statistics.median(abs(v-m) for v in s)}
        rng=random.Random(110110)
        for record in frozen["rows"]:
            data=bytes.fromhex(record["input"]);n,i,x=struct.unpack("<3Q",data)
            want=pack(gf2_oracle(pows,max(0,n-i),x));assert want.hex()==record["checksum"]
            keys=list(paths);raw={k:[] for k in keys}
            for j in range(106):
                order=keys[:];rng.shuffle(order)
                for k in order:
                    v=measured(paths[k],data,want)
                    if j>=5:raw[k].append(v)
            result={k:stats(v) for k,v in raw.items()};fast=min(rivals,key=lambda k:result[k]["median_ns"])
            goals={k:{"ratio":result[fast]["median_ns"]/result[k]["median_ns"],"fivefold":5*result[k]["median_ns"]<=result[fast]["median_ns"]} for k in variants}
            print("STC_S214_SCORE",json.dumps({"n":record["n"],"input_sha256":digest(data),"body":result,"fastest":fast,"goals":goals,"cpu":cpu,"production":False}),flush=True)
if __name__=="__main__":main()

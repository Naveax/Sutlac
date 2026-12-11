"""S88: native two-home register-only arithmetic update gate."""
import hashlib
import json
import pathlib
import os
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX, pack, run
from test_bootstrap_hash_intern import frame
from test_full_bootstrap_slice import lex_oracle

ROOT = pathlib.Path(__file__).parent
LEX = "lexer_bootstrap_class_block.stc"
P82 = "parse_bootstrap_token_budget.stc"
E82 = "emit_bootstrap_mem_cmp_io.stc"
P85 = "parse_bootstrap_wide_array.stc"
E85 = "emit_bootstrap_wide_array.stc"
P86 = "parse_bootstrap_wide_ir.stc"
E86 = "emit_bootstrap_wide_ir.stc"
P87 = "parse_bootstrap_input8.stc"
E87 = "emit_bootstrap_input8.stc"
E88 = "emit_bootstrap_home_home.stc"
PINS = ("9b2e79b4a11e98b7f395a3ec916131e30f985e9786c552489d2e15c9d9d0e30e",
        "d0033545b6c6340328907f4c9453d6e8557f9cc898b011196ba8b6e00fae6639",
        "747cde12b2f58170d4bee806ce25bb960910b07bf526afabcc4d81c047e2e029")

def digest(b):
    return hashlib.sha256(b).hexdigest()

def put(p, b):
    assert b[:4] == b"\x7fELF"
    assert struct.unpack_from("<QQ", b, 96) == (len(b), len(b))
    p.write_bytes(b)
    p.chmod(0o700)

def compile_stc(d, raw):
    status, tokens = run(d / "lexer", frame(raw))
    assert status == 0 and tokens == lex_oracle(raw), ("lexer", status, len(raw))
    status, ir = run(d / "parser", tokens)
    assert status == 0, ("parser", status, len(raw))
    status, elf = run(d / "emitter", ir)
    assert status == 0, ("emitter", status, len(raw))
    return elf

def source(name):
    return (ROOT / name).read_bytes()

def build(parent, d, names):
    d.mkdir()
    for name, src in zip(("lexer", "parser", "emitter"), names):
        put(d / name, compile_stc(parent, source(src)))
    return d

def exact_rebuild(d, nxt, names):
    build(d, nxt, names)
    for name in ("lexer", "parser", "emitter"):
        assert (d / name).read_bytes() == (nxt / name).read_bytes(), (d, name)
    return nxt

def parser(d, raw):
    status, tok = run(d / "lexer", frame(raw))
    assert status == 0 and tok == lex_oracle(raw)
    return run(d / "parser", tok)

def ir_count(data):
    words = struct.unpack("<" + "Q" * (len(data) // 8), data)
    na = words[0]
    nf = words[na + 1]
    pos = na + 2
    count = 0
    for _ in range(nf + 1):
        n = words[pos + 1]
        pos += 2 + 2 * n
        count += n
    assert pos == len(words)
    return count

def main():
    bundle = pathlib.Path(sys.argv[1]).resolve()
    subprocess.run(["sha256sum", "--strict", "--check", "--status", "SHA256SUMS"],
                   cwd=bundle, check=True)
    with tempfile.TemporaryDirectory() as td:
        t = pathlib.Path(td)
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
        for d in (a, b):
            print("STC_WIDE_COMPONENTS", d.name, json.dumps({
                name: {"bytes": (d / name).stat().st_size,
                       "sha256": digest((d / name).read_bytes())}
                for name in ("lexer", "parser", "emitter")}), flush=True)
        c = build(b, t / "s87", (LEX, P87, E87))
        c = exact_rebuild(c, t / "s87-rebuild", (LEX, P87, E87))
        c = exact_rebuild(c, t / "s87-rebuild2", (LEX, P87, E87))
        d = build(c, t / "s88", (LEX, P87, E88))
        d = exact_rebuild(d, t / "s88-rebuild", (LEX, P87, E88))
        d = exact_rebuild(d, t / "s88-rebuild2", (LEX, P87, E88))
        print("STC_HOME_HOME_COMPONENTS", json.dumps({
            name: {"bytes": (d / name).stat().st_size,
                   "sha256": digest((d / name).read_bytes())}
            for name in ("lexer", "parser", "emitter")}), flush=True)
        exe = t / "program"
        rng = random.Random(0x588)
        checks = opcode_cases = parity = 0
        ops = {"+": lambda x,y:x+y, "-": lambda x,y:x-y,
               "*": lambda x,y:x*y, "^": lambda x,y:x^y}
        bases = {"+": 0x01, "-":0x29, "^":0x31}
        # Independently enumerate encodings for all three existing homes,
        # including source == destination. The allocator chooses actual homes.
        for op, func in ops.items():
            for dst in range(3):
                for src in range(3):
                    names = "abc"
                    x, y = names[dst], names[src]
                    raw = ("let a=input64\nlet b=input64\nlet c=input64\n"
                           f"set {x}={x}{op}{y}\nwrite64 a\nwrite64 b\nwrite64 c\nexit 0\n").encode()
                    before = compile_stc(c, raw)
                    after = compile_stc(d, raw)
                    assert len(after) == len(before)-16, (op, dst, src, len(before), len(after))
                    encodings = set()
                    for rd in range(3):
                        for rs in range(3):
                            if op == "*":
                                inst = bytes((0x4d,0x0f,0xaf,0xc0+rd*8+rs))
                            else:
                                inst = bytes((0x4d,bases[op],0xc0+rs*8+rd))
                            encodings.add(inst+b"\x90"*(8-len(inst)))
                    assert any(inst in after for inst in encodings)
                    opcode_cases += 1
                    put(exe, after)
                    for vals in ((0,0,0),(MAX,MAX,MAX),(1<<63,1,3),
                                 (1,MAX,0),tuple(rng.getrandbits(64) for _ in range(3))):
                        expected = list(vals)
                        expected[dst] = func(vals[dst],vals[src]) & MAX
                        assert run(exe,pack(*vals)) == (0,pack(*expected)), (op,dst,src,vals)
                        checks += 1
        # Cold locals and non-self destinations must retain a safe route.
        raw = (b"let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\n"
               b"let i=0\nwhile i<9\nset a=a+b\nset b=b^c\nset c=c+d\nset d=d-a\nset i=i+1\nend\n"
               b"write64 a\nwrite64 b\nwrite64 c\nwrite64 d\nexit 0\n")
        put(exe,compile_stc(d,raw))
        for _ in range(64):
            vals=tuple(rng.getrandbits(64) for _ in range(4))
            a,bv,cv,dv=vals
            for _ in range(9):
                a=(a+bv)&MAX; bv^=cv; cv=(cv+dv)&MAX; dv=(dv-a)&MAX
            assert run(exe,pack(*vals)) == (0,pack(a,bv,cv,dv))
            checks += 1
        # Exact old native code where the new transform cannot match.
        for raw in (b"exit 0\n", b"write64 input8\nexit 0\n",
                    b"let a=input64\nset a=a+17\nwrite64 a\nexit 0\n",
                    b"let a=input64\nlet b=input64\nset a=b+1\nwrite64 a\nexit 0\n",
                    b"fn f(x,y)\nreturn x*y\nend\nwrite64 f(3,7)\nexit 0\n"):
            assert compile_stc(c,raw) == compile_stc(d,raw)
            parity += 1
        print("STC_HOME_HOME_ACCEPT",json.dumps({"opcode_cases":opcode_cases,
             "oracle_checks":checks,"old_exact_parity":parity,"native_exact_rebuilds":6,
             "stage0_after_seed":0,"general_allocator":False}),flush=True)
        if len(sys.argv)>2 and sys.argv[2]=="timing":
            subprocess.run([sys.executable,ROOT/"test_stc_home_home_rivals.py",
                            d,c/"emitter",d/"emitter"],check=True,timeout=400)

if __name__=="__main__":
    main()

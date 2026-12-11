"""S87: native raw stdin byte intrinsic and STC source framing."""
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
        print("STC_INPUT8_COMPONENTS", json.dumps({
            name: {"bytes": (c / name).stat().st_size,
                   "sha256": digest((c / name).read_bytes())}
            for name in ("lexer", "parser", "emitter")}), flush=True)
        exe = t / "program"
        checks = 0
        prior = (b"exit 0\n", b"write64 input64\nexit 0\n",
                 b"let x=0\nwhile x<5\nset x=x+1\nend\nwrite64 x\nexit 0\n",
                 b"array a[16384]\nset a[16383]=9\nwrite64 a[16383]\nexit 0\n",
                 b"write64 " + b"1+"*5000 + b"1\nexit 0\n")
        for raw in prior:
            assert parser(c, raw) == parser(b, raw)
            assert compile_stc(c, raw) == compile_stc(b, raw)
            checks += 1
        raw = b"write64 input8\nexit 0\n"
        status, ir = parser(c, raw)
        assert status == 0 and ir == pack(0, 0, 0, 4, 27, 0, 9, 0, 1, 0, 10, 0)
        code = compile_stc(c, raw)
        machine = pack(18388690070366094152, 7430637896, 17038521434534053135, 9603947594337780552, 260786386112, 1082287778126908095, 13260263217792683787, 2595350227602899200)
        assert code.count(machine) == 1
        put(exe, code)
        for value in range(256):
            assert run(exe, bytes((value,))) == (0, pack(value))
            checks += 1
        assert run(exe, b"") == (0, pack(256))
        checks += 1
        # Invalid descriptor and nonblocking empty pipe are errors, not EOF.
        p = subprocess.run([exe], capture_output=True, preexec_fn=lambda: os.close(0), timeout=10)
        assert (p.returncode, p.stdout, p.stderr) == (74, b"", b"")
        checks += 1
        rd, wr = os.pipe()
        try:
            os.set_blocking(rd, False)
            p = subprocess.run([exe], stdin=rd, capture_output=True, timeout=10)
            assert (p.returncode, p.stdout, p.stderr) == (74, b"", b"")
            checks += 1
        finally:
            os.close(rd)
            os.close(wr)
        for raw, data, expected in (
            (b"write64 input8*256+input8\nexit 0\n", b"\x12\x34", pack(0x1234)),
            (b"write64 input8\nwrite64 input8\nexit 0\n", b"", pack(256,256)),
            (b"write64 input8\nwrite64 input64\nexit 0\n", b"\xff"+pack(MAX), pack(255,MAX)),
            (b"let a=input8\nlet b=input8\nlet c=input8\nset a=a+1\nset b=b+2\nset c=c+3\nwrite64 input8\nwrite64 a\nwrite64 b\nwrite64 c\nexit 0\n",
             b"\x01\x02\x03\x04", pack(4,2,4,6)),
        ):
            put(exe, compile_stc(c, raw))
            assert run(exe, data) == (0, expected)
            checks += 1
        # Intrinsic is main-only and reserved in every declaration state.
        for raw in (b"let input8=1\nexit 0\n",
                    b"array input8[1]\nexit 0\n",
                    b"fn input8()\nreturn 1\nend\nexit 0\n",
                    b"fn f(input8)\nreturn 1\nend\nexit 0\n",
                    b"fn f()\nreturn input8\nend\nexit 0\n"):
            assert parser(c, raw) == (65, b"")
            checks += 1
        assert run(c / "emitter", pack(0,0,0,4,27,1,9,0,1,0,10,0)) == (65,b"")
        assert run(c / "emitter", pack(0,1,0,2,27,0,18,0,0,2,1,0,10,0)) == (65,b"")
        checks += 2
        # Native STC adapter: length header and packed little-endian bytes.
        # No output until the full bounded raw source has been read.
        adapter = t / "raw-frame"
        put(adapter, compile_stc(c, source("frame_bootstrap_raw.stc")))
        rng = random.Random(0x5787)
        for size in (0,1,2,7,8,9,15,16,17,255,256,8191,8192,8193,16384,32768,65535,65536,65537):
            data = bytes(rng.randrange(256) for _ in range(size))
            expected = (65,b"") if size > 65536 else (0,pack(size)+data+b"\0"*((-size)%8))
            assert run(adapter, data) == expected, size
            checks += 1
        raw = b"let x=input64\nwrite64 x+1\nexit 0\n"
        status, framed = run(adapter, raw)
        assert status == 0
        status, tokens = run(c / "lexer", framed)
        assert status == 0 and tokens == lex_oracle(raw)
        status, ir = run(c / "parser", tokens)
        assert status == 0
        status, elf = run(c / "emitter", ir)
        assert status == 0 and elf == compile_stc(c, raw)
        put(exe, elf)
        assert run(exe, pack(MAX)) == (0, pack(0))
        checks += 1
        print("STC_INPUT8_ACCEPT", json.dumps({"checks":checks,"native_exact_rebuilds":6,
              "raw_framer_bytes":adapter.stat().st_size,"raw_framer_sha256":digest(adapter.read_bytes()),
              "stage0_after_seed":0,"eof":256,"read_error":74,"source_limit":65536,
              "eintr":"static retry branch; dynamic signal injection not run",
              "standalone_cli":False}), flush=True)

if __name__ == "__main__":
    main()

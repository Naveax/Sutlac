"""S85/S86: bounded wide arena followed by coordinated native IR growth.
Only pinned STC components compile candidate sources after seed; no C calls.
The test harness is not the production driver."""
import hashlib
import json
import pathlib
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
        exe = t / "program"
        checks = 0
        def execute(d, raw, expected, values=()):
            nonlocal checks
            put(exe, compile_stc(d, raw))
            assert run(exe, pack(*values)) == expected, (d.name, len(raw), expected)
            checks += 1
        # Old valid inputs produce byte-identical executable and IR.
        old = (b"exit 0\n", b"write64 1+2*3\nexit 0\n",
               b"array a[8192]\nset a[8191]=input64\nwrite64 a[8191]\nexit 0\n",
               b"fn f(x)\nreturn x*17+3\nend\nwrite64 f(9)\nexit 0\n",
               b"let x=0\nwhile x<5\nset x=x+1\nend\nwrite64 x\nexit 0\n")
        parity = 0
        for raw in old:
            expected = compile_stc(seed, raw)
            for d in (a, b):
                assert parser(d, raw) == parser(seed, raw)
                assert compile_stc(d, raw) == expected
                parity += 1
        for d in (a, b):
            for length in (1, 8191, 8192, 8193, 16383, 16384):
                raw = f"array a[{length}]\nwrite64 a[{length-1}]\nset a[{length-1}]=input64\nwrite64 a[{length-1}]\nexit 0\n".encode()
                execute(d, raw, (0, pack(0, MAX)), (MAX,))
                raw = f"array a[{length}]\nwrite64 a[{length}]\nexit 0\n".encode()
                put(exe, compile_stc(d, raw))
                status, out = run(exe, b"")
                assert status > 0 and out == b"", (length, status, out)
                checks += 1
            for length in (0, 16385, MAX):
                assert parser(d, f"array a[{length}]\nexit 0\n".encode()) == (65, b"")
                assert run(d / "emitter", pack(1, length)) == (65, b"")
                checks += 2
            # Exact previous total arena cap; a larger individual array
            # must not increase the maximum total mmap reservation.
            prefix = b"".join(f"array a{i}[16384]\n".encode() for i in range(8))
            execute(d, prefix + b"set a0[16383]=1\nset a7[16383]=2\nwrite64 a0[16383]\nwrite64 a7[16383]\nexit 0\n", (0, pack(1, 2)))
            assert parser(d, prefix + b"array extra[1]\nexit 0\n") == (65, b"")
            assert run(d / "emitter", pack(9, *([16384] * 8), 1)) == (65, b"")
            checks += 2
            prefix = b"".join(f"array a{i}[8192]\n".encode() for i in range(16))
            execute(d, prefix + b"set a15[8191]=9\nwrite64 a15[8191]\nexit 0\n", (0, pack(9)))
        # Dense expressions cross old IR bound without exceeding source
        # bytes or token budget. Odd counts exercise the exact IR maximum.
        def expr(n):
            return b"1" + b"+1" * (n - 1)
        for n in (4094, 4095, 4096, 8189, 8190, 8191):
            raw = b"write64 " + expr(n) + b"\nexit 0\n"
            expected_count = 2*n + 2
            status, ir = parser(b, raw)
            if expected_count <= 16383:
                assert status == 0 and ir_count(ir) == expected_count
                execute(b, raw, (0, pack(n)))
            else:
                assert (status, ir) == (65, b"")
                checks += 1
            if expected_count > 8191:
                assert parser(a, raw) == (65, b"")
        for n in (8187, 8188):
            raw = b"if 0==1\nwrite64 9\nelse\nwrite64 " + expr(n) + b"\nend\nexit 0\n"
            status, ir = parser(b, raw)
            if n == 8187:
                assert status == 0 and ir_count(ir) == 16383, (status, len(ir))
                execute(b, raw, (0, pack(n)))
            else:
                assert (status, ir) == (65, b"")
                checks += 1
        # Cross 8192 in both branch directions, including break-chain
        # fixup. All values are checked with independent arithmetic.
        body = b"set x=x+1\n" * 2200
        raw = b"let x=0\nwhile x<1\nif x==0\n" + body + b"break\nend\nend\nwrite64 x\nexit 0\n"
        execute(b, raw, (0, pack(2200)))
        raw = b"let x=0\nwhile x<2200\n" + body + b"end\nwrite64 x\nexit 0\n"
        execute(b, raw, (0, pack(2200)))
        raw = b"let x=0\nif x==1\n" + body + b"else\nset x=7\nend\nwrite64 x\nexit 0\n"
        execute(b, raw, (0, pack(7)))
        # Fail closed on a forged oversized IR header before reading body.
        for count in (16384, MAX):
            assert run(b / "emitter", pack(0, 0, 0, count)) == (65, b"")
            checks += 1
        print("STC_WIDE_ACCEPT", json.dumps({"checks": checks, "old_exact_parity": parity,
              "exact_component_rebuilds": 9, "array_limit": 16384, "arena_elements": 131072,
              "ir_limit": 16383, "operator_stack": 8192, "source_limit": 65536,
              "stage0_after_seed": 0, "standalone_cli": False}), flush=True)

if __name__ == "__main__":
    main()

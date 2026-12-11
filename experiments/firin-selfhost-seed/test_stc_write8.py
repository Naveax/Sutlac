"""S92: exact native byte output, mixed word output and I/O failures."""
import hashlib
import json
import pathlib
import os
import random
import struct
import subprocess
import sys
import tempfile
import time
from test_bootstrap_bundle_regression import stats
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
P89 = "parse_bootstrap_argv.stc"
E89 = "emit_bootstrap_argv_buffered.stc"
P91 = "parse_bootstrap_filein.stc"
E91 = "emit_bootstrap_filein.stc"
P92 = "parse_bootstrap_write8.stc"
E92 = "emit_bootstrap_write8.stc"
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
        d = build(c, t / "s89", (LEX, P89, E89))
        d = exact_rebuild(d, t / "s89-rebuild", (LEX, P89, E89))
        d = exact_rebuild(d, t / "s89-rebuild2", (LEX, P89, E89))
        for name,pin in (("lexer","9b2e79b4a11e98b7f395a3ec916131e30f985e9786c552489d2e15c9d9d0e30e"),
                         ("parser","fbb9f08e4dc5f404953e2a62fa1ec2764053e253c9817789628ea4a607f08563"),
                         ("emitter","5d7fb390411faf0f53dadadab570bbeb9564208a638e9617aa7205e03065b8c3")):
            assert digest((d/name).read_bytes())==pin
        candidate=build(d,t/"s91",(LEX,P91,E91))
        candidate=exact_rebuild(candidate,t/"s91-rebuild",(LEX,P91,E91))
        candidate=exact_rebuild(candidate,t/"s91-rebuild2",(LEX,P91,E91))
        for name,pin in (("lexer","9b2e79b4a11e98b7f395a3ec916131e30f985e9786c552489d2e15c9d9d0e30e"),
                         ("parser","c0664a9f9dc6852cb8a33b190e0da0faf2db16741a1799991af405764fc3d0ce"),
                         ("emitter","334c3f50b09f41693ba8b28a8ca55e701c4c36a03edc86150dc4886bfa44bba8")):
            assert digest((candidate/name).read_bytes())==pin
        newer=build(candidate,t/"s92",(LEX,P92,E92))
        newer=exact_rebuild(newer,t/"s92-rebuild",(LEX,P92,E92))
        newer=exact_rebuild(newer,t/"s92-rebuild2",(LEX,P92,E92))
        print("STC_WRITE8_COMPONENTS",json.dumps({
              name:{"bytes":(newer/name).stat().st_size,
                    "sha256":digest((newer/name).read_bytes())}
              for name in ("lexer","parser","emitter")}),flush=True)
        exe=t/"program"
        checks=parity=0
        for raw in (b"exit 0\n",b"write64 input8\nexit 0\n",b"write64 argcount\nexit 0\n",
                    b"write64 argbyte[0]\nexit 0\n",b"write64 input64\nexit 0\n",
                    b"write64 filein[1]\nexit 0\n",
                    b"array a[16384]\nset a[16383]=9\nwrite64 a[16383]\nexit 0\n",
                    b"fn f(a,b)\nreturn a*b\nend\nwrite64 f(3,7)\nexit 0\n",
                    b"write64 "+b"1+"*5000+b"1\nexit 0\n"):
            assert parser(newer,raw)==parser(candidate,raw)
            assert compile_stc(newer,raw)==compile_stc(candidate,raw)
            parity+=1
        raw=b"write8 input64\nexit 0\n"
        assert parser(newer,raw)==(0,pack(0,0,0,4,11,0,31,0,1,0,10,0))
        elf=compile_stc(newer,raw)
        # Independently check exact fixed bytes and both signed rel32 targets.
        pattern=bytes.fromhex("58483dff000000760bbf4100000090e9")
        assert elf.count(pattern)==1
        off=elf.index(pattern)
        assert elf[off+20:off+32]==bytes.fromhex("4188841d0010000048ffc3e8")
        assert elf[off+36:off+40]==bytes.fromhex("900f1f00")
        assert off+20+struct.unpack_from("<i",elf,off+16)[0]==len(elf)-192+108
        assert off+36+struct.unpack_from("<i",elf,off+32)[0]==len(elf)-192+124
        put(exe,elf)
        for value in range(256):
            assert run(exe,pack(value))==(0,bytes((value,)))
            checks+=1
        for value in (256,257,65535,1<<32,1<<63,MAX):
            assert run(exe,pack(value))==(65,b"")
            checks+=1
        # Invalid byte must flush all prior accepted output, but no invalid byte.
        put(exe,compile_stc(newer,b"write64 17\nwrite8 42\nwrite64 99\nwrite8 input64\nexit 0\n"))
        assert run(exe,pack(256))==(65,pack(17)+b"\x2a"+pack(99))
        checks+=1
        rng=random.Random(0x592)
        # Word buffer near capacity, including exact 4096-byte flush.
        for count in (0,1,510,511,512,513,1023,1024):
            raw=(f"let i=0\nwhile i<{count}\nwrite64 i\nset i=i+1\nend\n"
                 "write8 255\nwrite64 18446744073709551615\nwrite8 0\nexit 0\n").encode()
            put(exe,compile_stc(newer,raw))
            assert run(exe,b"")==(0,pack(*range(count))+b"\xff"+pack(MAX)+b"\0")
            checks+=1
        raw=(b"let a=input64\nlet b=input64\nlet c=input64\nlet n=input64\nlet i=0\n"
             b"while i<n\nset a=a+1\nset b=b+2\nset c=c+3\nwrite8 i%256\n"
             b"write64 a\nwrite64 b\nwrite64 c\nset i=i+1\nend\nexit 0\n")
        put(exe,compile_stc(newer,raw))
        for n in (0,1,127,512,1000):
            a,b,c=(rng.getrandbits(64) for _ in range(3))
            expected=b"".join(bytes((i%256,))+pack((a+i+1)&MAX,(b+2*(i+1))&MAX,
                                                   (c+3*(i+1))&MAX) for i in range(n))
            assert run(exe,pack(a,b,c,n))==(0,expected)
            checks+=1
        # Closed stdout yields existing output-helper I/O error.
        put(exe,compile_stc(newer,b"write8 65\nexit 0\n"))
        q=subprocess.run([exe],capture_output=True,preexec_fn=lambda:os.close(1),timeout=10)
        assert (q.returncode,q.stdout,q.stderr)==(74,b"",b"")
        checks+=1
        with open("/dev/full","wb",buffering=0) as full:
            q=subprocess.run([exe],stdout=full,stderr=subprocess.PIPE,timeout=10)
            assert q.returncode==74 and not q.stderr
            checks+=1
        for raw in (b"let write8=1\nexit 0\n",b"array write8[1]\nexit 0\n",
                    b"fn write8()\nreturn 1\nend\nexit 0\n",
                    b"fn f(write8)\nreturn 1\nend\nexit 0\n",
                    b"fn f()\nwrite8 1\nreturn 0\nend\nexit 0\n",
                    b"write8\nexit 0\n",b"write8 1 2\nexit 0\n"):
            assert parser(newer,raw)==(65,b""),raw
            checks+=1
        for ir in (pack(0,0,0,4,1,1,31,1,1,0,10,0),
                   pack(0,0,0,3,31,0,1,0,10,0),
                   pack(0,0,0,5,1,1,1,2,31,0,1,0,10,0),
                   pack(0,1,0,4,1,1,31,0,1,0,18,0,0,2,1,0,10,0)):
            assert run(newer/"emitter",ir)==(65,b"")
            checks+=1
        # Real byte-for-byte file copy through STC-only filein/input8/write8.
        adapter=t/"raw-copy"
        put(adapter,compile_stc(newer,source("copy_bootstrap_raw.stc")))
        file=t/"source"
        for size in (0,1,7,8,9,255,4095,4096,4097,65536):
            data=bytes(rng.randrange(256) for _ in range(size))
            file.write_bytes(data)
            q=subprocess.run([adapter,file],input=b"not source",capture_output=True,timeout=10)
            assert (q.returncode,q.stdout,q.stderr)==(0,data,b"")
            assert file.read_bytes()==data
            checks+=1
        for args,status in (([],64),([file,file],64),([t/"missing"],66)):
            q=subprocess.run([adapter,*args],capture_output=True,timeout=10)
            assert (q.returncode,q.stdout,q.stderr)==(status,b"",b"")
            checks+=1
        print("STC_WRITE8_ACCEPT",json.dumps({"checks":checks,"old_exact_parity":parity,
              "native_exact_rebuilds":6,"stage0_after_seed":0,"raw_copy_bytes":adapter.stat().st_size,
              "raw_copy_sha256":digest(adapter.read_bytes()),"buffered_word_parity":True,
              "byte_flush_policy":"flush after every byte","standalone_cli":False}),flush=True)
if __name__=="__main__":
    main()

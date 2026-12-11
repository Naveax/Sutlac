"""S89/S90: native argv and shared buffered byte/word input."""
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
        print("STC_ARGV_COMPONENTS", json.dumps({
            name: {"bytes": (d / name).stat().st_size,
                   "sha256": digest((d / name).read_bytes())}
            for name in ("lexer", "parser", "emitter")}), flush=True)
        exe = t / "program"
        checks = parity = 0
        def launch(args, data=b""):
            q = subprocess.run(args, executable=exe, input=data,
                               capture_output=True, timeout=10)
            assert q.stderr == b"", q.stderr
            return q.returncode, q.stdout
        for raw in (b"exit 0\n",
                    b"write64 input64\nexit 0\n",
                    b"array a[16384]\nset a[16383]=9\nwrite64 a[16383]\nexit 0\n",
                    b"fn f(a,b)\nreturn a*b\nend\nwrite64 f(3,7)\nexit 0\n",
                    b"write64 "+b"1+"*5000+b"1\nexit 0\n"):
            assert parser(d, raw) == parser(c, raw)
            assert compile_stc(d, raw) == compile_stc(c, raw)
            parity += 1
        raw = b"write64 argcount\nexit 0\n"
        status, ir = parser(d, raw)
        assert status == 0 and ir == pack(0,0,0,4,28,0,9,0,1,0,10,0)
        elf = compile_stc(d, raw)
        assert elf.count(pack(74900186887679)) == 1
        put(exe, elf)
        for n in (0,1,2,15,64,256):
            args = [b"custom-argv0"] + [b""]*n
            assert launch(args) == (0,pack(n+1))
            checks += 1
        raw = b"write64 argbyte[input64]\nexit 0\n"
        status, ir = parser(d, raw)
        assert status == 0 and ir == pack(0,0,0,5,11,0,29,0,9,0,1,0,10,0)
        elf = compile_stc(d, raw)
        machine = pack(1218436217552965464,10036301950469094216,161145249623754068,18375940782877996032,16934102728864623552,10398811539615299589)
        assert elf.count(machine) == 1
        put(exe, elf)
        cases = [
            [b"argv0", b"", b"hello world", b"\xff\x80"],
            [b"",b"\x01",b"a/b c",b"-"],
            [b"custom",b"x"*65535+b"Z"],
            [b"x",b"a"*17,b"b"*4096],
        ]
        rng = random.Random(0x589)
        for _ in range(12):
            cases.append([bytes(rng.randrange(1,256) for _ in range(rng.randrange(0,64)))
                          for _ in range(rng.randrange(1,6))])
        for args in cases:
            for i,arg in enumerate(args):
                for j in sorted({0,1,7,15,255,4095,65535,
                                 min(len(arg),65535),min(max(0,len(arg)-1),65535)}):
                    want = arg[j] if j<len(arg) else 256
                    assert launch(args,pack(i*65536+j)) == (0,pack(want)), (i,j,len(arg))
                    checks += 1
            for i in (len(args),len(args)+1,65535,(1<<48)-1):
                assert launch(args,pack(i*65536+65535)) == (0,pack(256))
                checks += 1
        # Scan terminates at the first NUL, rather than reading adjacent argv.
        assert launch([b"a",b"",b"secret"],pack(65536+65535)) == (0,pack(256))
        checks += 1
        # Expression stack, read order, array brackets, nested intrinsic and
        # three register homes survive the intrinsic's scratch registers.
        raw = (b"array a[2]\nlet x=input64\nlet y=input64\nlet z=input64\n"
               b"set a[0]=argbyte[65536]\nset a[1]=argbyte[65536+1]\n"
               b"set x=x+1\nset y=y+2\nset z=z+3\n"
               b"write64 x\nwrite64 y\nwrite64 z\nwrite64 argcount\n"
               b"write64 a[0]*256+a[1]\nwrite64 argbyte[argbyte[0]-65]\n"
               b"write64 input8\nexit 0\n")
        put(exe,compile_stc(d,raw))
        assert launch([b"ABC",b"Hi"],pack(MAX,2,3)+b"\xfe") == (0,pack(0,4,6,2,0x4869,65,254))
        checks += 1
        for ident in (b"argcount",b"argbyte"):
            for raw in (b"let "+ident+b"=1\nexit 0\n",
                        b"array "+ident+b"[1]\nexit 0\n",
                        b"fn "+ident+b"()\nreturn 1\nend\nexit 0\n",
                        b"fn f("+ident+b")\nreturn 1\nend\nexit 0\n"):
                assert parser(d,raw) == (65,b""),raw
                checks += 1
        for raw in (b"fn f()\nreturn argcount\nend\nexit 0\n",
                    b"fn f()\nreturn argbyte[0]\nend\nexit 0\n",
                    b"write64 argbyte[]\nexit 0\n",
                    b"write64 argbyte[0)\nexit 0\n",
                    b"set argbyte[0]=5\nexit 0\n"):
            assert parser(d,raw) == (65,b""),raw
            checks += 1
        for ir in (pack(0,0,0,4,28,1,9,0,1,0,10,0),
                   pack(0,0,0,5,1,0,29,1,9,0,1,0,10,0),
                   pack(0,0,0,3,29,0,1,0,10,0),
                   pack(0,1,0,2,28,0,18,0,0,2,1,0,10,0),
                   pack(0,1,0,3,1,0,29,0,18,0,0,2,1,0,10,0)):
            assert run(d/"emitter",ir) == (65,b"")
            checks += 1
        # Preserve the previous framer as a pinned reference; new input8
        # intentionally changes its machine code, not its wire format.
        prior_adapter = t/"prior-frame"
        put(prior_adapter,compile_stc(c,source("frame_bootstrap_raw.stc")))
        assert digest(prior_adapter.read_bytes()) == "4fdd480ea290ee2e7f3f380aa2b13abd308fc360770345409beb44ec3fbf65c5"
        adapter = t/"frame"
        put(adapter,compile_stc(d,source("frame_bootstrap_raw.stc")))
        assert adapter.read_bytes() != prior_adapter.read_bytes()
        # Exact new buffered intrinsic and old IR contract.
        raw = b"write64 input8\nexit 0\n"
        assert parser(d,raw) == parser(c,raw)
        binary = compile_stc(d,raw)
        assert binary.count(pack(17740036417205011789,13469854499303702577,9459816579274379264,8701101028331027704,1099942126458860570,5316217099158635702,282265618468863,260786023168,1082287778126908095,74900193038347)) == 1
        put(exe,binary)
        byte_checks = 0
        for v in range(256):
            assert run(exe,bytes((v,))) == (0,pack(v))
            byte_checks += 1
        assert run(exe,b"") == (0,pack(256))
        byte_checks += 1
        q = subprocess.run([exe],capture_output=True,preexec_fn=lambda:os.close(0),timeout=10)
        assert (q.returncode,q.stdout,q.stderr)==(74,b"",b"")
        byte_checks += 1
        rd,wr = os.pipe()
        try:
            os.set_blocking(rd,False)
            q = subprocess.run([exe],stdin=rd,capture_output=True,timeout=10)
            assert (q.returncode,q.stdout,q.stderr)==(74,b"",b"")
            byte_checks += 1
        finally:
            os.close(rd)
            os.close(wr)
        # Both orderings; no loss when the shared 4KiB reader prefetches.
        for raw, data, expected in (
            (b"write64 input64\nwrite64 input8\nwrite64 input8\nexit 0\n", pack(MAX)+b"\xfe",pack(MAX,254,256)),
            (b"write64 input8\nwrite64 input64\nwrite64 input8\nexit 0\n", b"\x12"+pack(MAX)+b"\xfe",pack(18,MAX,254)),
            (b"write64 input8\nwrite64 input8\nexit 0\n",b"",pack(256,256)),
        ):
            put(exe,compile_stc(d,raw))
            assert run(exe,data)==(0,expected)
            byte_checks += 1
        raw = (b"let i=0\nwhile i<1000\nwrite64 input8\nwrite64 input64\n"
               b"write64 input8\nset i=i+1\nend\nwrite64 input8\nexit 0\n")
        put(exe,compile_stc(d,raw))
        data = bytes(rng.randrange(256) for _ in range(10000))
        expected = []
        for off in range(0,len(data),10):
            expected.extend((data[off],int.from_bytes(data[off+1:off+9],"little"),data[off+9]))
        assert run(exe,data)==(0,pack(*expected,256))
        byte_checks += 1
        # input64 still rejects truncated words, including after byte reads.
        put(exe,compile_stc(d,b"write64 input8\nwrite64 input64\nexit 0\n"))
        for tail in range(8):
            assert run(exe,b"A"+b"B"*tail)==(74,pack(65))
            byte_checks += 1
        # Independent framing oracle across partial words and 4KiB refill boundaries.
        for size in (0,1,2,7,8,9,4095,4096,4097,8191,8192,8193,32768,65535,65536,65537):
            data = bytes(rng.randrange(256) for _ in range(size))
            expected=(65,b"") if size>65536 else (0,pack(size)+data+b"\0"*((-size)%8))
            assert run(adapter,data)==expected,size
            assert run(prior_adapter,data)==expected,size
            byte_checks += 2
        # Deliberately fragmented pipe delivery; no reliance on one read per frame.
        data=b"ab"*2049+b"z"
        import threading
        rd,wr=os.pipe()
        def writer():
            with os.fdopen(wr,"wb",buffering=0) as stream:
                for pos in range(0,len(data),37):
                    stream.write(data[pos:pos+37])
        worker=threading.Thread(target=writer)
        worker.start()
        try:
            q=subprocess.run([adapter],stdin=rd,capture_output=True,timeout=10)
        finally:
            os.close(rd)
            worker.join(timeout=10)
        assert not worker.is_alive()
        assert (q.returncode,q.stdout,q.stderr)==(0,pack(len(data))+data+b"\0"*((-len(data))%8),b"")
        byte_checks += 1
        print("STC_BUFFERED_INPUT_ACCEPT",json.dumps({"checks":byte_checks,"refill_bytes":4096,
              "raw_framer_bytes":adapter.stat().st_size,"raw_framer_sha256":digest(adapter.read_bytes()),
              "mixed_byte_word":True,"dynamic_eintr":False}),flush=True)
        if len(sys.argv)>2 and sys.argv[2]=="timing":
            cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines()
                      if l.startswith("model name")),"unknown")
            for size in (0,1,4096,65536):
                data=bytes(rng.randrange(256) for _ in range(size))
                expected=(0,pack(size)+data+b"\0"*((-size)%8))
                paths={"s87":prior_adapter,"s90":adapter}
                samples={k:[] for k in paths}
                for i in range(106):
                    order=list(paths);rng.shuffle(order)
                    for name in order:
                        start=time.perf_counter_ns()
                        actual=run(paths[name],data)
                        elapsed=time.perf_counter_ns()-start
                        assert actual==expected
                        if i>=5:samples[name].append(elapsed)
                result={k:stats(v) for k,v in samples.items()}
                print("STC_BUFFERED_INPUT_SCORE",json.dumps({"cpu":cpu,"size":size,
                     "ratio":result["s87"]["median_ns"]/result["s90"]["median_ns"],
                     "runtime":result,"scope":"paired STC framing process, not independent rival"}),flush=True)
        print("STC_ARGV_ACCEPT",json.dumps({"checks":checks,"old_exact_parity":parity,
              "native_exact_rebuilds":6,"stage0_after_seed":0,"argv_offset_max":65535,
              "missing_or_end":256,"main_only":True,"standalone_cli":False}),flush=True)

if __name__=="__main__":
    main()

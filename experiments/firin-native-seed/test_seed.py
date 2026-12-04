"""Run from any directory; uses cc and Python only as development tools."""
import os
import pathlib
import random
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    p = pathlib.Path(tmp)
    cc = os.environ.get("CC", "cc")
    subprocess.run([cc, "-std=c17", "-D_POSIX_C_SOURCE=200809L", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2", str(ROOT / "firin.c"), "-o", str(p / "firin")], check=True)
    compiler = str(p / "firin")
    src, out = p / "in.stc", p / "out"
    env = dict(os.environ, PATH="")
    def compile_source(source):
        out.unlink(missing_ok=True)
        src.write_bytes(source)
        return subprocess.run([compiler, str(src), "-o", str(out)], env=env, capture_output=True, timeout=5)
    def positive(source, stdout, status):
        result = compile_source(source)
        assert result.returncode == 0, result.stderr
        binary = out.read_bytes()
        assert binary[:4] == b"\x7fELF" and binary[4:6] == b"\x02\x01"
        assert int.from_bytes(binary[56:58], "little") == 1
        assert int.from_bytes(binary[64:68], "little") == 1  # PT_LOAD only
        assert int.from_bytes(binary[68:72], "little") == 5  # RX, not writable
        run = subprocess.run([str(out)], env=env, capture_output=True, timeout=5)
        assert (run.stdout, run.returncode) == (stdout, status), (source, run.stdout, run.returncode)
        return binary
    cases = [(b'print "Hello, SUTLAC!\\n"\nexit (2 + 3) * 4 - 7\n', b"Hello, SUTLAC!\n", 13),
             (b'print "a"\nprint "b\\t\\\"\\\\"\nexit 0', b'ab\t"\\', 0),
             (b"exit 1 + 2 * 3", b"", 7), (b"exit 8 - 3 - 2", b"", 3),
             (b"exit 18446744073709551615 + 2", b"", 1), (b"exit 0 - 1", b"", 255),
             (b'print ""\nexit 0', b"", 0), (b"\r\nexit 42\r\n", b"", 42)]
    for case in cases:
        first = positive(*case)
        assert positive(*case) == first  # deterministic output
    rng = random.Random(20261203)
    for _ in range(100):
        a, b, c = (rng.randrange(2**64) for _ in range(3))
        positive(f"exit ({a} + {b}) * {c} - {a}".encode(), b"", ((a+b)*c-a)&255)
    negatives = [b"", b"exit", b"exit -1", b"exit 1 / 2", b"exit (1", b"exit 1 junk", b"exit 1\nexit 2", b"exit 18446744073709551616", b'print "bad\\q"\nexit 0', b'print "unterminated', b"exit 1\x00", b"exit " + b"("*66 + b"1" + b")"*66, b" "*65537, b'print "\xff"\nexit 0', b'print "x"\n'*2000+b'exit 0']
    for source in negatives:
        result = compile_source(source)
        assert result.returncode == 1 and result.stderr and not out.exists(), source[:80]
    out.write_bytes(b"preserve")
    src.write_bytes(b"exit 0")
    result = subprocess.run([compiler, str(src), "-o", str(out)], env=env, capture_output=True, timeout=5)
    assert result.returncode == 1 and out.read_bytes() == b"preserve"
    print("PASS: 8 deterministic cases, 100 seeded arithmetic cases, 15 negative cases, 1 output-preservation case (124 logical cases).")

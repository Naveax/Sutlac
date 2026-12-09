"""Independent Python oracles for native SUTLAC slices; not full self-host."""
import argparse
import pathlib
import random
import re
import struct
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).parent
MAX = (1 << 64) - 1
PUNCT = b"!()*+,-%<=[ ]^".replace(b" ", b"")
TOKEN = re.compile(rb"[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[ \t\r\n]+|[" + re.escape(PUNCT) + rb"]")

def pack(*words):
    return struct.pack("<" + "Q" * len(words), *words)

def lex(data):
    if len(data) > 4096:
        raise ValueError("length")
    pos = 0
    out = []
    while pos < len(data):
        m = TOKEN.match(data, pos)
        if not m:
            raise ValueError("character")
        token = m.group()
        if token[0] in b" \t\r\n":
            pass
        elif token[0] in b"0123456789":
            if m.end() < len(data) and re.match(rb"[A-Za-z_]", data[m.end():]):
                raise ValueError("numeric suffix")
            # Bounded independently without Python's decimal conversion length limit.
            number = int(token.lstrip(b"0") or b"0")
            if number > MAX:
                raise ValueError("overflow")
            out.extend((2, pos, len(token), number))
        elif token[0] in PUNCT:
            out.extend((3, pos, 1, token[0]))
        else:
            out.extend((1, pos, len(token), int.from_bytes(token[:4], "big")))
        pos = m.end()
    out.extend((0, len(data), 0, 0))
    return pack(*out)

def reserve(used, size, align, cap):
    if not (used < cap < MAX and 1 <= align <= 4096 and size > 0):
        return MAX
    start = ((used + align - 1) // align) * align
    return start if start + size <= cap else MAX

def run(exe, data):
    q = subprocess.run([exe], input=data, capture_output=True, timeout=10)
    assert q.stderr == b"", q.stderr
    return q.returncode, q.stdout

def checks(lexer, parser, arena, mode):
    rng = random.Random(0xB020809)
    lex_count = parse_count = arena_count = 0
    good = [b"", b"exit 0\n", b"exit 18446744073709551615", b"\t exit 0001\r\n",
            b"fn f(a,b)\nlet abc_123=0\nreturn a+b\nend",
            b"!() *+,-%<=[ ]^", b"a" * 4096, b"0" * 4096, b" " * 4096]
    atoms = [b"let", b"_X1234", b"return", b"0", b"999", b"18446744073709551615",
             b"=", b"!", b"(", b")", b"+", b"-", b"*", b"%", b"^", b"[", b"]", b","]
    for _ in range(160):
        good.append(b" ".join(rng.choices(atoms, k=rng.randrange(1, 35))))
    for data in good:
        expected = lex(data)
        assert run(lexer, pack(len(data), *data)) == (0, expected), data
        lex_count += 1
    bad = [b"a" * 4097, b"\x00", b"\xff", b"@", b"12abc", b"9_",
           b"18446744073709551616", b"999999999999999999999999", b"exit -", b"1.0"]
    # Minus is a valid single-character token; only syntax rejects "exit -".
    bad.remove(b"exit -")
    for data in bad:
        try:
            lex(data)
        except ValueError:
            pass
        else:
            raise AssertionError(("oracle accepted invalid data", data))
        status, _ = run(lexer, pack(len(data), *data))
        assert status == 65, (data, status)
        lex_count += 1
    for data, status in [(b"", 74), (pack(2, 65), 74), (pack(1, 256), 65),
                         (pack(MAX), 65)]:
        assert run(lexer, data)[0] == status
        lex_count += 1
    for v in [0, 1, 255, MAX, *[rng.getrandbits(64) for _ in range(100)]]:
        data = f" \texit {v}\n".encode()
        status, tokens = run(lexer, pack(len(data), *data))
        assert status == 0 and tokens == lex(data)
        assert run(parser, tokens) == (0, pack(v))
        parse_count += 1
    for data in [b"", b"exit", b"exit -1", b"exit1", b"Exit 1", b"exit 1 2",
                 b"let 1", b"exit 1+2", b"exit 1!"]:
        assert run(parser, lex(data))[0] in (65, 74), data
        parse_count += 1
    for tokens in [pack(1, 4093, 4, 1702390132),
                   pack(1, 0, 4, 1702390132, 2, 3, 1, 1),
                   pack(1, 0, 4, 1702390132, 2, 5, MAX, 1),
                   pack(1, 0, 4, 1702390132, 2, 5, 1, 1, 0, 5, 0, 0)]:
        assert run(parser, tokens) == (65, b"")
        parse_count += 1
    cases = [(0, 1, 1, 1), (1, 1, 8, 9), (1, 2, 8, 9),
             (MAX-2, 1, 4096, MAX-1), (0, MAX, 1, MAX),
             (0, 0, 1, 8), (0, 1, 0, 8), (0, 1, 4097, 8192),
             (3, 4, 3, 10), (0, MAX-1, 1, MAX-1)]
    for _ in range(400):
        cases.append((rng.randrange(0, 8192), rng.randrange(0, 8192),
                      rng.randrange(0, 5000), rng.randrange(0, 16384)))
        cases.append(tuple(rng.getrandbits(64) for _ in range(4)))
    for used, size, align, cap in cases:
        assert run(arena, pack(used, size, align, cap)) == (0, pack(reserve(used, size, align, cap))), (used, size, align, cap)
        arena_count += 1
    print("BOOTSTRAP_SLICES", mode, "lexer", lex_count, "parser", parse_count,
          "arena_offset", arena_count, "PASS", flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("firin", type=pathlib.Path)
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        for mode, flags in [("scalar", ["--no-opt"]), ("optimized", []), ("adaptive", ["--auto-v109"])]:
            binaries = []
            for name in ["lexer_ascii", "parse_exit_tokens", "arena_offset"]:
                exe = pathlib.Path(tmp) / (mode + "_" + name)
                subprocess.run([args.firin.resolve(), ROOT / (name + ".stc"), "-o", exe, *flags],
                               check=True, timeout=120)
                binaries.append(exe)
            checks(*binaries, mode)
    print("LANGUAGE_HEAP NOT_RUN; FULL_SELFHOST NOT_RUN; FROZEN_5X NOT_RUN")

if __name__ == "__main__":
    main()

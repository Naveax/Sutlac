"""Source bytes -> SUTLAC compiler slice -> actual Linux ELF -> full-width result."""
import pathlib
import random
import re
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
PAT=re.compile(rb"write64 ([0-9]+)([+*^-])([0-9]+)\nexit 0\n")
def oracle(s):
    if len(s)>4096:return None
    m=PAT.fullmatch(s)
    if not m:return None
    a,op,b=m.groups()
    a=int(a.lstrip(b"0") or b"0");b=int(b.lstrip(b"0") or b"0")
    if a>MAX or b>MAX:return None
    return {b"+":a+b,b"-":a-b,b"^":a^b,b"*":a*b}[op]&MAX
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    rng=random.Random(0xB08911)
    sources=[b"write64 0+0\nexit 0\n",b"write64 "+b"0"*4078+b"+1\nexit 0\n"]
    for op in "+-*^":
        for a,b in [(0,0),(MAX,1),(1,MAX),(MAX,MAX),(1<<63,2),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(60)]]:
            sources.append(f"write64 {a}{op}{b}\nexit 0\n".encode())
    sources += [b"",b"write64 1+2\nexit 0",b"write64 1+2\nexit 1\n",b"write64 1+2\nexit 0\n\n",
                b"write64 +2\nexit 0\n",b"write64 1+\nexit 0\n",b"write64 1/2\nexit 0\n",
                b"write64 18446744073709551616+1\nexit 0\n",b"write64 1*18446744073709551616\nexit 0\n",
                b"write64 1 +2\nexit 0\n",b"write64 1+2\x00exit 0\n",b"write64 1+2\nexit 0\r\n",
                b"write64 "+b"0"*4080+b"+1\nexit 0\n"]
    for _ in range(100):
        v=bytearray(rng.choice(sources[:262]))
        if v:
            v[rng.randrange(len(v))]=rng.randrange(256)
        sources.append(bytes(v))
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        for mode,flags in [("scalar",["--no-opt"]),("optimized",[]),("adaptive",["--auto-v109"])]:
            compiler=t/(mode+"_compiler");native=t/"native"
            subprocess.run([cc,ROOT/"compile_arithmetic_source.stc","-o",compiler,*flags],check=True,timeout=120)
            ok=bad=0
            for s in sources:
                expected=oracle(s);status,data=run(compiler,pack(len(s),*s))
                if expected is None:
                    assert (status,data)==(65,b""),(s[:60],status)
                    bad+=1;continue
                assert status==0 and len(data)==264 and data[:4]==b"\x7fELF"
                assert run(compiler,pack(len(s),*s))==(0,data)
                native.write_bytes(data);native.chmod(0o700)
                assert run(native,b"")==(0,pack(expected))
                ok+=1
            valid=b"write64 1+2\nexit 0\n"
            assert run(compiler,pack(len(valid),*valid[:-1]))==(74,b"")
            assert run(compiler,pack(len(valid),256,*valid[1:]))==(65,b"")
            print("SOURCE_TO_ELF",mode,ok,"valid",bad+2,"rejects PASS",flush=True)
    print("FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

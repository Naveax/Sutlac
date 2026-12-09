"""Native array modules: independent state oracle, Stage0 differential, and bounds."""
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run
from test_function_module import module

ROOT=pathlib.Path(__file__).parent
def framed(sizes,funcs,main):
    return pack(len(sizes),*sizes)+module(funcs,main)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xA2218)
    good=[
        ("array a[4]\nwrite64 a[0]\nwrite64 a[3]\nexit 0\n",[],(0,pack(0,0))),
        ("array a[2]\narray b[2]\nset a[1]=17\nset b[0]=MAXVAL\nwrite64 a[0]+a[1]\nwrite64 b[0]\nwrite64 b[1]\nexit 0\n".replace("MAXVAL",str(MAX)),[],(0,pack(17,MAX,0))),
        ("fn idx(x)\nreturn x+1\nend\narray a[8]\narray b[8]\nset a[2]=4\nset b[a[2]]=17\nset a[idx(0)]=b[a[2]]+a[2]\nwrite64 a[1]\nexit 0\n",[],(0,pack(21))),
        ("array a[8]\nlet x=a[7]\nlet i=0\nwhile i<8\nset a[i]=i*3+1\nset i=i+1\nend\nset i=0\nwhile i<8\nset x=x+a[i]\nset i=i+1\nend\nwrite64 x\nexit 0\n",[],(0,pack(92))),
        ("array a[4]\nset a[input64]=input64\nwrite64 a[input64]\nexit 0\n",[3,MAX,3],(0,pack(MAX))),
        ("array a[1]\nwrite64 17\nwrite64 a[1]\nexit 0\n",[],(76,pack(17))),
        ("array a[1]\nset a[18446744073709551615]=7\nexit 0\n",[],(76,b"")),
        ("array a[4]\nwrite64 a[input64]\nexit 0\n",[4],(76,b"")),
        ("array a[4]\nset a[input64]=input64\nexit 0\n",[4],(74,b"")),
        ("array a[4096]\nset a[4095]=18446744073709551615\nwrite64 a[4095]\nwrite64 a[0]\nexit 0\n",[],(0,pack(MAX,0))),
    ]
    max_arrays="".join(f"array a{i}[4096]\n" for i in range(16))+"".join(f"set a{i}[4095]={i+1}\n" for i in range(16))+"".join(f"write64 a{i}[4095]\nwrite64 a{i}[0]\n" for i in range(16))+"exit 0\n"
    good.append((max_arrays,[],(0,pack(*(v for i in range(16) for v in (i+1,0))))))
    for _ in range(80):
        a=[0]*7;b=[0]*11;lines=["array a[7]","array b[11]"]
        for j in range(20):
            i=rng.randrange(7);k=rng.randrange(11);v=rng.getrandbits(64)
            a[i]=(b[k]+v)&MAX
            lines.append(f"set a[{i}]=b[{k}]+{v}")
            b[k]=(a[i]^b[k])&MAX
            lines.append(f"set b[{k}]=a[{i}]^b[{k}]")
        lines.extend(f"write64 a[{i}]" for i in range(7))
        lines.extend(f"write64 b[{i}]" for i in range(11))
        lines.append("exit 0")
        good.append(("\n".join(lines)+"\n",[],(0,pack(*(a+b)))))
    bad=[
        "array a[0]\nexit 0\n","array a[4097]\nexit 0\n",
        "array a[input64]\nexit 0\n","array a[2]\narray a[3]\nexit 0\n",
        "array a[2]\nlet a=0\nexit 0\n","let x=0\narray a[2]\nexit 0\n",
        "array a[2]\nset a=1\nexit 0\n","array a[2]\nwrite64 a\nexit 0\n",
        "array a[2]\nwrite64 a[]\nexit 0\n","array a[2]\nwrite64 a[1,0]\nexit 0\n",
        "array a[2]\nwrite64 a[1)\nexit 0\n","array a[2]\nwrite64 (a[1]]\nexit 0\n",
        "array a[2]\nset a[1]\nexit 0\n","array a[2]\nset a[1]=\nexit 0\n",
        "array a[2]\nset a[(1)]=a[0)\nexit 0\n",
        "array a[2]\nfn f()\nreturn a[0]\nend\nexit 0\n",
        "fn f()\narray a[2]\nreturn 0\nend\nexit 0\n",
        "fn f()\nreturn 1\nend\narray f[2]\nexit 0\n",
        "fn f(a)\nreturn a\nend\narray b[2]\nwrite64 f(b[1,0])\nexit 0\n",
        "".join(f"array a{i}[1]\n" for i in range(17))+"exit 0\n",
    ]
    malformed=[
        pack(17),pack(1,0),pack(1,4097),
        framed([],[],[(1,0),(22,0),(9,0),(1,0),(10,0)]),
        framed([1],[],[(1,0),(22,1),(9,0),(1,0),(10,0)]),
        framed([1],[],[(1,0),(22,MAX),(9,0),(1,0),(10,0)]),
        framed([1],[],[(22,0),(9,0),(1,0),(10,0)]),
        framed([1],[],[(1,0),(23,0),(1,0),(10,0)]),
        framed([1],[],[(1,0),(1,1),(23,1),(1,0),(10,0)]),
        framed([1],[(0,[(1,0),(22,0),(18,0)])],[(1,0),(10,0)]),
        framed([1],[(0,[(1,0),(1,1),(23,0),(1,0),(18,0)])],[(1,0),(10,0)]),
        framed([1],[],[(1,0),(1,1),(23,0),(1,1),(7,0),(1,0),(10,0)]),
    ]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);native=t/"native";direct=t/"direct";src=t/"src.stc"
        for mode in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            lex,parse,emit=[t/(x+mode) for x in ("lex","parse","emit")]
            for name,out in [("lexer_program",lex),("parse_array_module",parse),("emit_array_module",emit)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,mode],check=True,timeout=120)
            def compile_source(s):
                raw=s.encode()
                st,tokens=run(lex,pack(len(raw),*raw))
                if st:return st,b""
                st,ir=run(parse,tokens)
                if st:return st,b""
                return run(emit,ir)
            cases=rejects=0
            for s,values,want in good:
                st,elf=compile_source(s)
                assert st==0 and elf[:4]==b"\x7fELF",(mode,s[:100],st)
                assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
                assert compile_source(s)==(0,elf)
                native.write_bytes(elf);native.chmod(0o700)
                actual=run(native,pack(*values))
                assert actual==want,(mode,s[:100],actual,want)
                src.write_text(s);direct.unlink(missing_ok=True)
                subprocess.run([cc,src,"-o",direct,mode],check=True,timeout=120)
                assert run(direct,pack(*values))==want,(s[:100],values)
                cases+=1
            for s in bad:
                assert compile_source(s)==(65,b""),(mode,s[:100]);rejects+=1
            for raw in malformed:
                assert run(emit,raw)==(65,b""),(mode,raw[:80]);rejects+=1
            for raw in [b"",pack(1),pack(1,1),pack(0,0,0,1,10)]:
                assert run(emit,raw)==(74,b"");rejects+=1
            print("ARRAY_MODULE",mode,cases,"native programs",rejects,"rejects PASS",flush=True)
    print("FUNCTION_ARRAYS NOT_RUN; DYNAMIC_HEAP NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

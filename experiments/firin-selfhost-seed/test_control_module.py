"""Integrated native function + control module: independent oracle and Stage0."""
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run
from test_function_module import module

ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    emitter=sys.argv[2] if len(sys.argv)==3 else "emit_control_module"
    assert emitter in ("emit_control_module","emit_control_module_peephole")
    rng=random.Random(0xC016)
    good=[
        ("exit 0\n",[],(0,b"")),
        ("fn f(a,b)\nlet x=a+b\nset x=x*3\nreturn x\nend\nlet y=f(input64,input64)\nwrite64 y\nexit 0\n",[5,7],(0,pack(36))),
        ("fn f(a)\nlet x=a\nlet i=0\nwhile i<5\nset x=x+i\nset i=i+1\nend\nreturn x\nend\nwrite64 f(input64)\nwrite64 f(1)\nexit 0\n",[MAX],(0,pack(9,11))),
        ("fn f(a)\nlet x=a\nif x<3\nset x=x+7\nelse\nset x=x*2\nend\nreturn x\nend\nfn g(b)\nlet x=f(b)\nreturn f(x)+b\nend\nlet x=g(input64)\nwrite64 x\nexit 0\n",[2],(0,pack(20))),
        ("fn f(a)\nlet i=0\nlet x=0\nwhile i<a\nset i=i+1\nif i==2\ncontinue\nend\nif i==5\nbreak\nend\nset x=x+i\nend\nreturn x\nend\nwrite64 f(9)\nexit 0\n",[],(0,pack(8))),
        ("fn f()\nreturn 3\nend\nlet x=0\nwhile x<f()\nset x=x+1\nend\nif f()==x\nwrite64 f()+x\nend\nexit 0\n",[],(0,pack(6))),
        ("fn f(a,b)\nlet x=a\nlet y=b\nset x=y\nreturn x+y\nend\nlet x=100\nwrite64 x+f(7,9)+x\nwrite64 x\nexit 0\n",[],(0,pack(218,100))),
        ("fn f(a)\nlet x=a\nreturn x\nend\nwrite64 f(input64)+f(input64)\nexit 0\n",[MAX,2],(0,pack(1))),
    ]
    for _ in range(90):
        x=rng.getrandbits(64); n=rng.randrange(20); c=rng.getrandbits(64)
        y=x
        for i in range(n):
            y=((y+c)^i)&MAX if i%2==0 else (y*3+i)&MAX
        s=("fn step(a,b)\nreturn (a+"+str(c)+")^b\nend\n"
           "fn calc(a,n)\nlet x=a\nlet i=0\nlet parity=0\n"
           "while i<n\nif parity==0\nset x=step(x,i)\nset parity=1\n"
           "else\nset x=x*3+i\nset parity=0\nend\nset i=i+1\nend\nreturn x\nend\n"
           "let x=input64\nlet n=input64\nwrite64 calc(x,n)\nwrite64 x\nexit 0\n")
        good.append((s,[x,n],(0,pack(y,x))))
    boundary="fn f(a)\n"+"".join(f"let v{i}={i}\n" for i in range(63))+"set v62=v0+v62+a\nreturn v62\nend\nwrite64 f(9)\nexit 0\n"
    bad=[
        "fn f(a)\nset a=2\nreturn a\nend\nexit 0\n",
        "fn f(a)\nlet a=2\nreturn a\nend\nexit 0\n",
        "fn f()\nlet x=x\nreturn x\nend\nexit 0\n",
        "fn f()\nlet x=input64\nreturn x\nend\nexit 0\n",
        "fn f()\nlet x=1\nwrite64 x\nreturn x\nend\nexit 0\n",
        "fn f()\nif 1==1\nreturn 1\nend\nreturn 0\nend\nexit 0\n",
        "fn f()\nlet x=1\nwhile x<2\nlet y=1\nend\nreturn x\nend\nexit 0\n",
        "fn f()\nlet x=1\nreturn x\nend\nwrite64 x\nexit 0\n",
        "fn f()\nreturn 1\nend\nlet f=2\nexit 0\n",
        "fn f()\nreturn f()\nend\nexit 0\n",
        "fn f(a)\nreturn a\nend\nif f()<1\nend\nexit 0\n",
        "fn f()\nlet x=0\nbreak\nreturn x\nend\nexit 0\n",
        "fn f()\nlet x=0\nwhile x<1\nend\nend\nexit 0\n",
        "fn f()\nlet x=0\nset x=1\nlet y=2\nreturn x\nend\nexit 0\n",
        "fn f(a)\n"+"".join(f"let v{i}=0\n" for i in range(64))+"return a\nend\nexit 0\n",
        "fn f()\nreturn 1\nend\nif (f()<2)\nend\nexit 0\n",
    ]
    malformed=[
        module([(0,[(16,3),(1,1),(18,0)])],[(1,0),(10,0)]), # cross-body
        module([(0,[(1,1),(18,0)])],[(16,0),(1,0),(10,0)]),
        module([(0,[(1,1),(7,0),(16,0),(6,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(6,0),(18,0)])],[(1,0),(10,0)]),
        module([(1,[(1,1),(8,0),(6,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(1,1),(7,1),(1,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(1,1),(1,2),(12,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(1,1),(15,2),(1,1),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(1,1),(18,0),(1,1),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(11,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(17,0),(18,0)])],[(1,0),(10,0)]),
        module([],[(1,1),(7,0),(1,1),(9,0),(1,1),(7,1),(1,0),(10,0)]),
        module([],[(16,2),(1,1),(1,2),(2,0),(10,0)]),
        module([],[(16,MAX),(1,0),(10,0)]),
        module([],[(1,1),(7,0),(1,1),(8,MAX),(1,0),(10,0)]),
        module([],[(1,0),(18,0)]),
    ]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);native=t/"native";direct=t/"direct";src=t/"source.stc"
        for mode in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            lex,parse,emit=[t/(x+mode) for x in ("lex","parse","emit")]
            for name,out in [("lexer_program",lex),("parse_control_module",parse),(emitter,emit)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,mode],check=True,timeout=120)
            def compile_source(s):
                raw=s.encode()
                st,tokens=run(lex,pack(len(raw),*raw))
                if st:return st,b""
                st,ir=run(parse,tokens)
                if st:return st,b""
                return run(emit,ir)
            cases=rejects=0
            for s,values,want in good+[(boundary,[],(0,pack(71)))]:
                st,elf=compile_source(s)
                assert st==0 and elf[:4]==b"\x7fELF",(mode,s[:100],st)
                assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
                assert compile_source(s)==(0,elf)
                native.write_bytes(elf);native.chmod(0o700)
                assert run(native,pack(*values))==want,(mode,s[:100],want)
                if s!=boundary:
                    src.write_text(s);direct.unlink(missing_ok=True)
                    subprocess.run([cc,src,"-o",direct,mode],check=True,timeout=120)
                    assert run(direct,pack(*values))==want,(s,values)
                cases+=1
            for s in bad:
                assert compile_source(s)==(65,b""),(mode,s[:100]);rejects+=1
            for raw in malformed:
                assert run(emit,raw)==(65,b""),(mode,raw[:80]);rejects+=1
            assert run(emit,pack(0,0,1,10))==(74,b"");rejects+=1
            st,elf=compile_source("fn f(a)\nreturn a\nend\nwrite64 f(7)\nwrite64 f(input64)\nexit 0\n")
            assert st==0
            native.write_bytes(elf);native.chmod(0o700)
            assert run(native,b"")==run(native,b"x")==(74,pack(7));rejects+=2
            print("CONTROL_MODULE",emitter,mode,cases,"native programs",rejects,"rejects PASS",flush=True)
    print("GENERAL_EARLY_RETURN NOT_RUN; ARRAYS NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

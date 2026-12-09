"""SUTLAC lexer -> parser -> verifier/emitter -> native program."""
import ast
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
OPS={ast.Add:lambda a,b:a+b,ast.Sub:lambda a,b:a-b,
     ast.Mult:lambda a,b:a*b,ast.BitXor:lambda a,b:a^b}
def oracle(source,inputs):
    env={};data=iter(inputs);out=[]
    def evaluate(node):
        if isinstance(node,ast.Constant):return node.value
        if isinstance(node,ast.Name):
            if node.id=="input64":return next(data)
            return env[node.id]
        a,b=evaluate(node.left),evaluate(node.right)
        return OPS[type(node.op)](a,b)&MAX
    for line in source.splitlines():
        line=line.strip()
        if not line:continue
        cmd,expr=line.split(None,1)
        if cmd in ("let","set"):
            name,expr=expr.split("=",1)
            env[name.strip()]=evaluate(ast.parse(expr.strip(),mode="eval").body)
        else:
            result=evaluate(ast.parse(expr.strip(),mode="eval").body)
            if cmd=="exit":return result&255,pack(*out)
            assert cmd=="write64"
            out.append(result)
    raise AssertionError("missing exit")
def payload(ir):return pack(len(ir),*(x for row in ir for x in row))
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xB09101)
    valid=[("exit 0\n",[]),("exit 257\n",[]),
           ("let x=input64\nlet y=input64\nset x=x+y\nwrite64 x\nwrite64 y\nexit 0\n",[MAX,1]),
           ("let abcdefg1=5\nlet abcdefg2=7\nwrite64 abcdefg1*abcdefg2\nexit 0\n",[]),
           ("\nlet x=7\n\nset x=(x+1)*3\nwrite64 x\nexit x\n\n",[]),
           ("write64 input64+(input64*input64)\nexit 0\n",[1,2,3]),
           ("let x=0\nset x=18446744073709551615+1\nwrite64 x\nexit 0\n",[])]
    valid.append(("".join(f"let v{i}={i}\n" for i in range(64))+
                  "set v63=v0+v63\nwrite64 v63\nexit 0\n",[]))
    names=["alpha","beta","gamma","delta","epsilon","zeta"]
    for _ in range(80):
        values=[rng.getrandbits(64) for _ in names]
        lines=[f"let {v}=input64" for v in names]
        for _ in range(8):
            a,b,c=[rng.choice(names) for _ in range(3)]
            op=rng.choice("+-*^")
            lines.append(f"set {a}=({b}{op}{c})+{rng.getrandbits(64)}")
            if rng.randrange(3)==0:lines.append(f"write64 {a}")
        lines+=["write64 alpha+zeta","exit 0"]
        valid.append(("\n".join(lines)+"\n",values))
    invalid=["","exit 0","let x=1\n","let x=x+1\nexit 0\n",
             "let x=1\nlet x=2\nexit 0\n","set x=3\nexit 0\n",
             "let x=1\nwrite64 x\nlet y=2\nexit 0\n",
             "let abcdefghi=1\nexit 0\n","let input64=1\nexit 0\n",
             "let u8=1\nexit 0\n","let x=(1+2\nexit 0\n","let x=1 2\nexit 0\n",
             "let x=1+\nexit 0\n","write64 unknown\nexit 0\n",
             "exit 0\nwrite64 1\n","exit 0\nexit 0\n","exit ()\n","exit 0;\n",
             "let x\nexit 0\n","let x 1\nexit 0\n",
             "let x=18446744073709551616\nexit 0\n",
             "".join(f"let v{i}=1\n" for i in range(65))+"exit 0\n"]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);native=t/"native"
        for flag in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            lexer,parser,emitter=[t/(name+flag) for name in ("lexer","parser","emitter")]
            for name,out in [("lexer_program",lexer),("parse_program",parser),("emit_program",emitter)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,flag],check=True,timeout=120)
            def compile_source(s):
                raw=s.encode();status,tokens=run(lexer,pack(len(raw),*raw))
                if status:return status,b""
                status,ir=run(parser,tokens)
                if status:return status,b""
                return run(emitter,ir)
            passed=rejects=0
            for s,values in valid:
                status,elf=compile_source(s)
                assert status==0 and elf[:4]==b"\x7fELF",(flag,s[:100],status)
                assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
                assert compile_source(s)==(0,elf)
                native.write_bytes(elf);native.chmod(0o700)
                assert run(native,pack(*values))==oracle(s,values),(flag,s[:100])
                passed+=1
            for s in invalid:
                assert compile_source(s)==(65,b""),(flag,s[:100]);rejects+=1
            for ir in [[],[(1,0)],[(10,0)],[(6,0),(10,0)],
                       [(1,1),(8,0),(1,0),(10,0)],[(1,1),(7,1),(1,0),(10,0)],
                       [(1,0),(10,0),(1,0)],[(11,1),(10,0)],[(1,0),(10,1)],
                       [(1,0),(9,0),(1,1),(7,0),(1,0),(10,0)],
                       [(1,1),(1,2),(9,0),(1,0),(10,0)],[(1,1),(12,0)],
                       [(1,0),(7,0),(1,1),(8,MAX),(1,0),(10,0)]]:
                assert run(emitter,payload(ir))==(65,b""),ir;rejects+=1
            assert run(emitter,pack(1,1))==(74,b"");rejects+=1
            status,elf=compile_source("write64 17\nletx\nexit 0\n")
            assert (status,elf)==(65,b"");rejects+=1
            status,elf=compile_source("write64 17\nwrite64 input64\nexit 0\n")
            assert status==0
            native.write_bytes(elf);native.chmod(0o700)
            assert run(native,b"")==run(native,b"x")==(74,pack(17));rejects+=2
            print("PROGRAM_PIPELINE",flag,passed,"native programs",rejects,"rejects PASS",flush=True)
    print("GENERAL_CONTROL_FLOW NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

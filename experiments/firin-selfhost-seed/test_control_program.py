"""Structured control source -> SUTLAC parser -> checked native ELF.
Independent expected results and direct Stage0 differential on admitted source."""
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
def payload(ir):return pack(len(ir),*(x for row in ir for x in row))
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    rng=random.Random(0xB0912)
    good=[
        ("exit 0\n",[],(0,b"")),
        ("let x=input64\nif x<10\nwrite64 1\nelse\nwrite64 2\nend\nexit 0\n",[9],(0,pack(1))),
        ("let x=input64\nif x<10\nwrite64 1\nelse\nwrite64 2\nend\nexit 0\n",[10],(0,pack(2))),
        ("if 1==1\nend\nif 1!=1\nelse\nend\nexit 0\n",[],(0,b"")),
        ("let i=0\nwhile i<0\nwrite64 1\nend\nexit 0\n",[],(0,b"")),
        ("let i=0\nlet j=0\nlet acc=0\nwhile i<4\nset j=0\nwhile j<3\nif j!=1\nset acc=acc+i*j\nelse\nset acc=acc+7\nend\nset j=j+1\nend\nset i=i+1\nend\nwrite64 acc\nexit 0\n",[],(0,pack(40))),
        ("if 0<18446744073709551615\nwrite64 3\nend\nexit 0\n",[],(0,pack(3))),
        ("if 18446744073709551615<0\nwrite64 1\nelse\nwrite64 4\nend\nexit 0\n",[],(0,pack(4))),
        ("if (input64+1)==(input64*2)\nwrite64 input64\nelse\nwrite64 8\nend\nwrite64 input64\nexit 0\n",[5,3,19,21],(0,pack(19,21))),
        ("if input64==0\nwrite64 input64\nelse\nwrite64 8\nend\nexit 0\n",[1],(0,pack(8))),
    ]
    for _ in range(100):
        x=rng.getrandbits(64); n=rng.randrange(20); c=rng.getrandbits(64)
        y=x
        for i in range(n):
            y=((y+c)^i)&MAX if i%2==0 else (y*3+i)&MAX
        source=("let x=input64\nlet n=input64\nlet i=0\nlet parity=0\n"
                "while i<n\nif parity==0\nset x=(x+"+str(c)+")^i\n"
                "set parity=1\nelse\nset x=x*3+i\nset parity=0\nend\n"
                "set i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0\n")
        good.append((source,[x,n],(0,pack(y,n))))
    good += [
        ("let i=0\nwhile i<10\nset i=i+1\nif i==4\nbreak\nend\nwrite64 i\nend\nexit 0\n",[],(0,pack(1,2,3))),
        ("let i=0\nwhile i<6\nset i=i+1\nif i==2\ncontinue\nend\nif i==4\ncontinue\nend\nwrite64 i\nend\nexit 0\n",[],(0,pack(1,3,5,6))),
        ("let i=0\nlet j=0\nwhile i<3\nset i=i+1\nset j=0\nwhile j<9\nset j=j+1\nif j==1\ncontinue\nelse\nif j==3\nbreak\nend\nend\nwrite64 i*10+j\nend\nif i==2\ncontinue\nend\nwrite64 i\nend\nexit 0\n",[],(0,pack(12,1,22,32,3))),
        ("let x=input64\nwhile x!=0\nif x==1\nbreak\nelse\nif x==2\nbreak\nend\nend\nset x=x-1\nend\nwrite64 x\nexit 0\n",[8],(0,pack(2))),
        ("let x=0\nwhile x<5\nbreak\nend\nwhile x<3\nset x=x+1\ncontinue\nend\nwrite64 x\nexit 0\n",[],(0,pack(3))),
    ]
    # Deep structured parser boundary, independent of Stage0 nesting policy.
    deep="if 1==1\n"*64+"write64 17\n"+"end\n"*64+"exit 0\n"
    bad=["if 1\nend\nexit 0\n","if 1=1\nend\nexit 0\n",
         "if 1= =1\nend\nexit 0\n","if 1!1\nend\nexit 0\n",
         "if 1<2<3\nend\nexit 0\n","if (1<2)\nend\nexit 0\n",
         "if 1<2\nexit 0\nend\nexit 0\n","if 1<2\nlet x=1\nend\nexit 0\n",
         "else\nexit 0\n","end\nexit 0\n","while 1<2\nelse\nend\nexit 0\n",
         "if 1<2\nelse\nelse\nend\nexit 0\n","if 1<2\nend 1\nexit 0\n",
         "if 1<2\nelse 1\nend\nexit 0\n","if 1<2\n","while 1<2\nend\n",
         "write64 1<2\nexit 0\n","if 1<\nend\nexit 0\n",
         "if 1==1\n"*65+"end\n"*65+"exit 0\n"]
    bad += ["break\nexit 0\n","continue\nexit 0\n","if 1==1\nbreak\nend\nexit 0\n","if 1==1\ncontinue\nend\nexit 0\n","while 1==1\nbreak 1\nend\nexit 0\n","while 1==1\ncontinue 1\nend\nexit 0\n"]
    malformed=[
        [(1,1),(7,0),(16,0),(1,0),(10,0)], # declaration bypass
        [(16,2),(1,2),(1,3),(2,0),(9,0),(1,0),(10,0)], # into expression
        [(16,99),(1,0),(10,0)],[(16,MAX),(1,0),(10,0)],
        [(1,0),(15,2),(1,0),(10,0)], # non-bool condition
        [(1,1),(1,2),(12,0),(9,0),(1,0),(10,0)],
        [(1,1),(1,2),(12,0),(16,4),(1,0),(10,0)],
        [(1,1),(1,2),(12,0),(15,2),(1,0),(10,0)],
        [(1,1),(16,2),(1,0),(10,0)], # jump with live expr
        [(1,1),(1,2),(13,1),(15,4),(1,0),(10,0)],
        [(1,0),(16,2),(7,0),(1,0),(10,0)],
        [(1,0),(10,0),(16,0)],[(1,0),(17,0)],
    ]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);native=t/"native";stage0=t/"stage0";source=t/"source.stc"
        for flag in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            lexer,parser,emitter=[t/(name+flag) for name in ("lexer","parser","emitter")]
            for name,out in [("lexer_program",lexer),("parse_control_program",parser),("emit_control_program",emitter)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,flag],check=True,timeout=120)
            def compile_source(s):
                raw=s.encode();status,tokens=run(lexer,pack(len(raw),*raw))
                if status:return status,b""
                status,ir=run(parser,tokens)
                if status:return status,b""
                return run(emitter,ir)
            passed=rejects=0
            for s,values,want in good+[(deep,[],(0,pack(17)))]:
                status,elf=compile_source(s);assert status==0 and elf[:4]==b"\x7fELF",(flag,s[:100],status)
                assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
                assert compile_source(s)==(0,elf)
                native.write_bytes(elf);native.chmod(0o700)
                assert run(native,pack(*values))==want,(flag,s[:100],run(native,pack(*values)),want)
                if s!=deep:
                    source.write_text(s);stage0.unlink(missing_ok=True)
                    subprocess.run([cc,source,"-o",stage0,flag],check=True,timeout=120)
                    assert run(stage0,pack(*values))==want,(s,values)
                passed+=1
            for s in bad:
                assert compile_source(s)==(65,b""),(flag,s[:100]);rejects+=1
            for ir in malformed:
                assert run(emitter,payload(ir))==(65,b""),(flag,ir);rejects+=1
            assert run(emitter,pack(1,16))==(74,b"");rejects+=1
            status,elf=compile_source("if 1==1\nwrite64 17\nwrite64 input64\nend\nexit 0\n")
            assert status==0
            native.write_bytes(elf);native.chmod(0o700)
            assert run(native,b"")==run(native,b"x")==(74,pack(17));rejects+=2
            print("CONTROL_PROGRAM",flag,passed,"native programs",rejects,"rejects PASS",flush=True)
    print("FUNCTION_CALLS NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

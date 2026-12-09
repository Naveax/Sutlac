"""Native lexer -> postfix parser -> verified ELF -> executable; independent AST oracle."""
import ast
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
OPS={ast.Add:2,ast.Sub:3,ast.Mult:4,ast.BitXor:5}
def oracle(source):
    def walk(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:
            assert 0<=node.value<=MAX
            return node.value,[(1,node.value)]
        a,ac=walk(node.left);b,bc=walk(node.right);op=OPS[type(node.op)]
        return [a+b,a-b,a*b,a^b][op-2]&MAX,ac+bc+[(op,0)]
    return walk(ast.parse(source,mode="eval").body)
def ir_payload(ir):return pack(len(ir),*(v for row in ir for v in row))
def main():
    default,wide=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
    rng=random.Random(0xB0911)
    valid=["0","1+2*3","(1+2)*3","10-3-2","2^3+4*5","1+2^3+4",
           "18446744073709551615+1","0-18446744073709551615",
           "("*1024+"1"+")"*1024,"+".join(["1"]*2048)]
    def gen(depth):
        if depth==0 or rng.randrange(4)==0:return str(rng.getrandbits(64))
        a=gen(depth-1);b=gen(depth-1);s=a+rng.choice("+-*^")+b
        return "("+s+")" if rng.randrange(2) else s
    valid+= [gen(5) for _ in range(220)]
    # Python AST nesting is deliberately bypassed only for explicit known boundary fixtures.
    invalid=[""," ","()","1+","-1","+1","1 2","1(2)","(1)2","(1+2","1+2)","1**2",
             "1/2","1%2","foo","1==2","1<2","18446744073709551616","2\x00+1",
             "("*2048+"1"+")"*2048,"+".join(["1"]*2049)]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td)
        lexer=t/"lexer"
        subprocess.run([default,ROOT/"lexer_ascii.stc","-o",lexer,"--no-opt"],check=True,timeout=120)
        for flag in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            parser=t/("parse"+flag);emitter=t/("emit"+flag);native=t/"native"
            for name,out in [("parse_expression_tokens",parser),("emit_postfix_elf",emitter)]:
                subprocess.run([wide,ROOT/(name+".stc"),"-o",out,flag],check=True,timeout=120)
            count=0
            for source in valid:
                raw=source.encode()
                status,tokens=run(lexer,pack(len(raw),*raw))
                assert status==0,source
                status,ir=run(parser,tokens)
                assert status==0,(flag,source[:80],status)
                if source==valid[8]:value,expected=1,[(1,1)]
                elif source==valid[9]:value,expected=2048,None
                else:value,expected=oracle(source)
                if expected is not None:assert ir==ir_payload(expected),(source,ir)
                status,data=run(emitter,ir)
                assert status==0 and data[:4]==b"\x7fELF"
                assert struct.unpack_from("<QQ",data,96)==(len(data),len(data))
                assert run(emitter,ir)==(0,data)
                native.write_bytes(data);native.chmod(0o700)
                assert run(native,b"")== (0,pack(value)),(source[:80],value)
                count+=1
            rejected=0
            for source in invalid:
                raw=source.encode()
                status,tokens=run(lexer,pack(len(raw),*raw))
                if status==0:assert run(parser,tokens)==(65,b""),source
                else:assert status==65,source
                rejected+=1
            malformed=[(pack(0),65),(pack(4096),65),(pack(1,2,0),65),(pack(1,6,0),65),
                       (pack(2,1,1,1,2),65),(pack(3,1,1,1,2,2,1),65),
                       (pack(1,1),74),(b"",74)]
            for raw,status in malformed:
                assert run(emitter,raw)==(status,b"");rejected+=1
            for raw,status in [(pack(2,0,1,3,0,0,0,0),65),
                               (pack(2,4096,1,3),65),
                               (pack(2,0,1,3,3,0,1,43),65),
                               (pack(2,0,1,3),74)]:
                assert run(parser,raw)==(status,b"");rejected+=1
            print("EXPRESSION_PIPELINE",flag,count,"native",rejected,"rejects PASS",flush=True)
    print("FULL_SELFHOST NOT_RUN; FROZEN_5X NOT_RUN")
if __name__=="__main__":main()

"""Actual native runtime-bound expression pipeline with independent AST oracle."""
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
def oracle(source,values):
    def walk(node):
        if isinstance(node,ast.Constant):
            return node.value,[(1,node.value)]
        if isinstance(node,ast.Name):
            i=ord(node.id)-97
            return values[i],[(6,i)]
        a,ac=walk(node.left);b,bc=walk(node.right);op=OPS[type(node.op)]
        return [a+b,a-b,a*b,a^b][op-2]&MAX,ac+bc+[(op,0)]
    return walk(ast.parse(source,mode="eval").body)
def main():
    default,wide=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
    rng=random.Random(0x1A2601)
    valid=["a","z","a+a","a-b*c","(a+b)*(a-b)","a^z^a","a+(b+c)*(d+e)",
           "18446744073709551615+a","1+2*3","a*(b*(c*(d*(e*(f*(g*h))))))"]
    def gen(depth):
        if depth==0 or rng.randrange(3)==0:
            return chr(97+rng.randrange(26)) if rng.randrange(3) else str(rng.getrandbits(64))
        a,b=gen(depth-1),gen(depth-1)
        s=a+rng.choice("+-*^")+b
        return "("+s+")" if rng.randrange(2) else s
    valid += [gen(4) for _ in range(100)]
    invalid=["foo","aa","a0","A","_","a b","a(b)","a+","a/2","(a+z","a==z","a+18446744073709551616"]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);lexer=t/"lexer"
        subprocess.run([default,ROOT/"lexer_ascii.stc","-o",lexer,"--no-opt"],check=True,timeout=120)
        for flag in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            parser=t/("p"+flag);emitter=t/("e"+flag);native=t/"native"
            for name,out in [("parse_input_expression",parser),("emit_input_expression",emitter)]:
                subprocess.run([wide,ROOT/(name+".stc"),"-o",out,flag],check=True,timeout=120)
            cases=rejects=0
            for s in valid:
                raw=s.encode();status,tokens=run(lexer,pack(len(raw),*raw));assert status==0,s
                status,ir=run(parser,tokens);assert status==0,(flag,s)
                _,expected=oracle(s,[0]*26)
                assert ir==pack(len(expected),*(x for row in expected for x in row))
                status,elf=run(emitter,ir);assert status==0 and elf[:4]==b"\x7fELF"
                assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
                assert run(emitter,ir)==(0,elf)
                native.write_bytes(elf);native.chmod(0o700)
                n=max((v+1 for op,v in expected if op==6),default=0)
                for values in [[0]*26,[MAX]*26,list(range(26)),[rng.getrandbits(64) for _ in range(26)]]:
                    value,_=oracle(s,values)
                    assert run(native,pack(*values[:n]))==(0,pack(value)),(s,values)
                    cases+=1
                if n:
                    assert run(native,pack(*([0]*(n-1))))==(74,b"")
                    assert run(native,pack(*([0]*(n-1)))+b"x")==(74,b"")
                    rejects+=2
            for s in invalid:
                raw=s.encode();status,tokens=run(lexer,pack(len(raw),*raw))
                if status==0:assert run(parser,tokens)==(65,b""),s
                else:assert status==65
                rejects+=1
            for ir,status in [(pack(1,6,26),65),(pack(1,6,MAX),65),(pack(2,6,0,6,1),65),
                              (pack(1,6),74),(pack(1,7,0),65),(pack(1,2,0),65)]:
                assert run(emitter,ir)==(status,b"");rejects+=1
            print("INPUT_EXPRESSION",flag,len(valid),"programs",cases,"native cases",rejects,"rejects PASS",flush=True)
    print("GENERAL_VARIABLE_DECLARATIONS NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

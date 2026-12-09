"""Independent function-tree model vs actual native CALL/RET and Stage0."""
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
def flatten(t):
    op=t[0]
    if op in (1,6,11):return [(op,t[1])]
    if op==17:return [q for child in t[2] for q in flatten(child)]+[(17,t[1])]
    return flatten(t[1])+flatten(t[2])+[(op,0)]
def evaluate(t,funcs,params,inputs):
    op=t[0]
    if op==1:return t[1]
    if op==6:return params[t[1]]
    if op==11:return next(inputs)
    if op==17:
        args=[evaluate(a,funcs,params,inputs) for a in t[2]]
        return evaluate(funcs[t[1]][1],funcs,args,inputs)
    a,b=[evaluate(x,funcs,params,inputs) for x in t[1:]]
    return [a+b,a-b,a*b,a^b][op-2]&MAX
def module(funcs,main):
    words=[len(funcs)]
    for argc,body in funcs+[(0,main)]:
        words.extend((argc,len(body)))
        words.extend(x for pair in body for x in pair)
    return pack(*words)
def source(t):
    op=t[0]
    if op==1:return str(t[1])
    if op==6:return "a"+str(t[1])
    if op==11:return "input64"
    if op==17:return "f"+str(t[1])+"("+",".join(source(x) for x in t[2])+")"
    return "("+source(t[1])+"+-*^"[op-2]+source(t[2])+")"
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xF01316)
    def const(v):return (1,v)
    def arg(i):return (6,i)
    def call(i,*args):return (17,i,args)
    def chain(argc):
        t=const(0)
        for i in range(argc):t=(2,t,(4,const(i+1),arg(i)))
        return t
    fixtures=[([],const(7)),([(0,const(MAX))],call(0)),
        ([(1,arg(0)),(2,(3,arg(0),arg(1)))],call(1,call(0,const(7)),const(2))),
        ([(16,chain(16)),(16,(2,call(0,*[arg(i) for i in reversed(range(16))]),arg(0)))],
         call(1,*[const(i+1) for i in range(16)])),
        ([(3,(2,arg(0),(3,arg(1),arg(2)))),(1,(2,arg(0),call(0,arg(0),const(12),const(3))))],
         (2,const(100),call(1,(11,0))))]
    def gen(depth,argc,funcs,allow_read):
        if depth==0 or rng.randrange(4)==0:
            if argc and rng.randrange(2):return arg(rng.randrange(argc))
            if allow_read and rng.randrange(3)==0:return (11,0)
            return const(rng.getrandbits(64))
        if funcs and rng.randrange(4)==0:
            f=rng.randrange(len(funcs))
            return call(f,*[gen(depth-1,argc,funcs,allow_read) for _ in range(funcs[f][0])])
        return (rng.randrange(2,6),gen(depth-1,argc,funcs,allow_read),gen(depth-1,argc,funcs,allow_read))
    for _ in range(90):
        funcs=[]
        for _ in range(rng.randrange(1,5)):
            argc=rng.randrange(5)
            funcs.append((argc,gen(3,argc,funcs,False)))
        fixtures.append((funcs,gen(3,0,funcs,True)))
    # 64 acyclic function frames, separate from Stage0 historical function capacity.
    long=[(0,const(1))]
    for i in range(1,64):long.append((0,(2,call(i-1),const(1))))
    fixtures.append((long,call(63)))
    rejects=[
        pack(65),pack(0,1,1,10,0),pack(0,0,0),pack(0,0,4096),
        module([(17,[(1,0),(18,0)])],[(1,0),(10,0)]),
        module([(1,[(6,1),(18,0)])],[(1,0),(10,0)]),
        module([(1,[(6,MAX),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(17,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(11,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(1,1),(9,0),(1,0),(18,0)])],[(1,0),(10,0)]),
        module([(0,[(1,1),(18,0),(1,2),(18,0)])],[(1,0),(10,0)]),
        module([(1,[(6,0),(18,0)])],[(17,0),(10,0)]),
        module([],[(17,MAX),(10,0)]),module([],[(6,0),(10,0)]),
        module([],[(1,1),(18,0)]),module([],[(1,1),(10,0),(1,0),(10,0)]),
        module([],[(1,1),(1,2),(2,1),(10,0)]),
        module([],[(1,1)]*65+[(10,0)]),
        module([],[(1,1),(9,0)]),
    ]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);native=t/"native";direct=t/"direct";src=t/"src.stc"
        for flag in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            emit=t/("emit"+flag)
            subprocess.run([cc,ROOT/"emit_function_module.stc","-o",emit,flag],check=True,timeout=120)
            cases=0
            for funcs,expr in fixtures:
                raw=module([(a,flatten(v)+[(18,0)]) for a,v in funcs],flatten(expr)+[(9,0),(1,0),(10,0)])
                status,elf=run(emit,raw);assert status==0 and elf[:4]==b"\x7fELF",(flag,funcs)
                assert struct.unpack_from("<QQ",elf,96)==(len(elf),len(elf))
                assert run(emit,raw)==(0,elf)
                native.write_bytes(elf);native.chmod(0o700)
                # Direct Stage0 is a distinct compiler path, not an interpreter.
                common=len(funcs)<=16 and len(flatten(expr))<200
                if common:
                    src.write_text("".join("fn f"+str(i)+"("+",".join("a"+str(j) for j in range(a))+")\nreturn "+source(v)+"\nend\n" for i,(a,v) in enumerate(funcs))+"write64 "+source(expr)+"\nexit 0\n")
                    direct.unlink(missing_ok=True)
                    subprocess.run([cc,src,"-o",direct,flag],check=True,timeout=120)
                for values in [[0]*256,[MAX]*256,[rng.getrandbits(64) for _ in range(256)]]:
                    want=(0,pack(evaluate(expr,funcs,[],iter(values))))
                    assert run(native,pack(*values))==want
                    if common:assert run(direct,pack(*values))==want
                    cases+=1
            for raw in rejects:assert run(emit,raw)==(65,b""),(flag,raw[:80])
            for raw in [b"",pack(0,0,1,10)]:assert run(emit,raw)==(74,b"")
            print("FUNCTION_MODULE",flag,len(fixtures),"modules",cases,"native cases",len(rejects)+2,"rejects PASS",flush=True)
    print("SOURCE_FUNCTION_PARSER NOT_RUN; RECURSION NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

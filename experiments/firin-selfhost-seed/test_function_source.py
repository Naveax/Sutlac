"""Native source function pipeline, exact module framing and independent oracle."""
import pathlib
import random
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run
from test_function_module import flatten,evaluate,module,source

ROOT=pathlib.Path(__file__).parent
def main():
    cc=pathlib.Path(sys.argv[1]).resolve();rng=random.Random(0xF0914)
    def c(x):return (1,x)
    def a(i):return (6,i)
    def call(i,*args):return (17,i,args)
    good=[([],c(17)), ([(0,c(MAX))],call(0)),
          ([(2,(3,a(0),a(1))), (1,(4,call(0,a(0),c(1)),a(0)))],call(1,(11,0))),
          ([(0,c(7)),(2,(2,a(0),a(1)))],(2,call(1,call(0),call(0)),call(0)))]
    expr=c(0)
    for i in range(16):expr=(2,expr,(4,c(i+1),a(i)))
    good.append(([(16,expr)],call(0,*[(11,0)]*16)))
    chain=[(0,c(1))]
    for i in range(1,64):chain.append((0,(2,call(i-1),c(1))))
    good.append((chain,call(63)))
    for _ in range(80):
        funcs=[(2,(rng.randrange(2,6),a(0),a(1)))]
        for i in range(rng.randrange(1,5)):
            funcs.append((2,(rng.randrange(2,6),call(i,a(1),a(0)),c(rng.getrandbits(64)))))
        expr=call(len(funcs)-1,(11,0),call(0,c(rng.getrandbits(64)),(11,0)))
        good.append((funcs,expr))
    bad=["fn f()\nreturn f()\nend\nexit 0\n",
         "fn f()\nreturn g()\nend\nfn g()\nreturn 1\nend\nexit 0\n",
         "fn f(a,a)\nreturn a\nend\nexit 0\n",
         "fn f(f)\nreturn f\nend\nexit 0\n",
         "fn f(a,)\nreturn a\nend\nexit 0\n",
         "fn f(,a)\nreturn a\nend\nexit 0\n",
         "fn f(a)\nreturn b\nend\nexit 0\n",
         "fn f()\nreturn input64\nend\nexit 0\n",
         "fn f()\nwrite64 1\nreturn 0\nend\nexit 0\n",
         "fn f()\nreturn 1\nreturn 2\nend\nexit 0\n",
         "fn f()\nreturn 1\nexit 0\n",
         "fn f()\nreturn 1\nend\nfn f()\nreturn 2\nend\nexit 0\n",
         "fn f(a)\nreturn a\nend\nwrite64 f()\nexit 0\n",
         "fn f(a)\nreturn a\nend\nwrite64 f(1,2)\nexit 0\n",
         "fn f(a,b)\nreturn a+b\nend\nwrite64 f(1,)\nexit 0\n",
         "fn f(a,b)\nreturn a+b\nend\nwrite64 f(,1)\nexit 0\n",
         "fn f()\nreturn 1\nend\nwrite64 f(1)\nexit 0\n",
         "fn f()\nreturn 1\nend\nwrite64 f\nexit 0\n",
         "fn f()\nreturn 1\nend\nwrite64 f(+)\nexit 0\n",
         "fn f()\nreturn 1\nend\nwrite64 (f(),2)\nexit 0\n",
         "write64 1\nfn f()\nreturn 1\nend\nexit 0\n",
         "return 1\nexit 0\n","write64 1\n","exit 0\nwrite64 1\n",
         "fn f("+",".join("a"+str(i) for i in range(17))+")\nreturn 1\nend\nexit 0\n",
         "".join("fn f"+str(i)+"()\nreturn 0\nend\n" for i in range(65))+"exit 0\n"]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);native=t/"native"
        for mode in ("--no-opt","--wide-reg-cache","--wide-live-alloc"):
            lex,parse,emit=[t/(x+mode) for x in ("lex","parse","emit")]
            for name,out in [("lexer_program",lex),("parse_function_module",parse),("emit_function_module",emit)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,mode],check=True,timeout=120)
            def parse_source(s):
                raw=s.encode()
                st,tokens=run(lex,pack(len(raw),*raw))
                if st:return st,b""
                return run(parse,tokens)
            cases=0
            for funcs,expr in good:
                s="".join("fn f"+str(i)+"("+",".join("a"+str(j) for j in range(n))+")\nreturn "+source(v)+"\nend\n" for i,(n,v) in enumerate(funcs))+"write64 "+source(expr)+"\nexit 0\n"
                st,ir=parse_source(s)
                want=module([(n,flatten(v)+[(18,0)]) for n,v in funcs],flatten(expr)+[(9,0),(1,0),(10,0)])
                assert (st,ir)==(0,want),(mode,s[:120])
                st,elf=run(emit,ir);assert st==0 and elf[:4]==b"\x7fELF"
                native.write_bytes(elf);native.chmod(0o700)
                for values in [[0]*64,[MAX]*64,[rng.getrandbits(64) for _ in range(64)]]:
                    assert run(native,pack(*values))==(0,pack(evaluate(expr,funcs,[],iter(values))))
                    cases+=1
            for s in bad:assert parse_source(s)==(65,b""),(mode,s[:100])
            print("FUNCTION_SOURCE",mode,len(good),"modules",cases,"native cases",len(bad),"rejects PASS",flush=True)
    print("CONTROL_FUNCTION_INTEGRATION NOT_RUN; FULL_SELFHOST NOT_RUN")
if __name__=="__main__":main()

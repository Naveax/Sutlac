"""Early returns, loop exits, CFG fallthrough rejection and effect preservation."""
import os, pathlib, random, struct, subprocess, tempfile
from test_inherited import build, MASK
from test_v5 import main as inherited
ROOT=pathlib.Path(__file__).resolve().parent

def main():
    inherited()
    rng=random.Random(20261206); count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp); c=p/'firin'; src=p/'case.stc'; exe=p/'case'; build(c)
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        env=dict(os.environ,PATH='')
        def compile_source(s):
            exe.unlink(missing_ok=True); src.write_text(s)
            return subprocess.run([c,src,'-o',exe,*flags],env=env,capture_output=True,timeout=5)
        def run(s,values,expected,status=0):
            nonlocal count
            r=compile_source(s);assert r.returncode==0,(s,r.stderr)
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',v) for v in expected),b''),(s,values,r.returncode,r.stdout.hex(),expected)
            count+=1
        f='fn choose(a,b)\nif a<b\nreturn a+b\nelse\nreturn a^b\nend\nend\n'
        for _ in range(100):
            a,b=rng.randrange(1<<64),rng.randrange(1<<64)
            run(f+'let a=input64\nlet b=input64\nwrite64 choose(a,b)\nwrite64 a\nwrite64 b\nexit 0',[a,b],[(a+b if a<b else a^b)&MASK,a,b])
        loop='fn work(n)\nlet i=0\nlet x=0\nwhile i<n\nset i=i+1\nif i%3==0\ncontinue\nend\nif i==17\nbreak\nend\nset x=x+i\nif x>0\nreturn x\nend\nend\nreturn x\nend\n'
        # No greater-than operator in this slice; use reversed less-than.
        loop=loop.replace('x>0','0<x')
        for n in range(30):run(loop+'write64 work(input64)\nexit 0',[n],[int(n>0)])
        nested='let i=0\nlet j=0\nlet x=0\nwhile i<5\nset i=i+1\nset j=0\nwhile j<10\nset j=j+1\nif j==2\ncontinue\nend\nif j==4\nbreak\nend\nset x=x+i*j\nend\nif i==3\ncontinue\nend\nset x=x+100\nend\nwrite64 x\nexit 0'
        run(nested,[],[460])
        run('fn safe(a)\nif a==0\nreturn 7\nend\nreturn 5%a\nend\nwrite64 safe(input64)\nexit 0',[0],[7])
        run('fn f(a)\nreturn a\nreturn 1%0\nend\nwrite64 f(9)\nexit 0',[],[9])
        run('fn f(a)\nif a==0\nreturn 7\nelse\nreturn 1%0\nend\nend\nwrite64 f(1)\nexit 0',[],[],75)
        run('fn f(a)\nwhile a!=0\nreturn a\nend\nreturn 0\nend\nwrite64 f(9)\nexit 0',[],[9])
        run('fn f(a)\nif a==0\nreturn 7\nelse\nif a==1\nreturn 8\nelse\nreturn 9\nend\nend\nend\nwrite64 f(1)\nexit 0',[],[8])
        run('fn f(a)\nreturn a\nend\nfn g(a)\nif a==0\nreturn f(4)\nend\nreturn f(a)\nend\nwrite64 g(0)+g(8)\nexit 0',[],[12])
        run('let x=0\nwhile x<3\nset x=x+1\ncontinue\nwrite64 1%0\nend\nwrite64 x\nexit 0',[],[3])
        run('let x=0\nwhile x<3\nbreak\nwrite64 1%0\nend\nwrite64 x\nexit 0',[],[0])
        # Pure return diamonds: every comparison and mixed arithmetic arm.
        for cmp in ['<','==','!=']:
            for op1,op2 in [('+','^'),('-','*'),('*','-'),('^','+')]:
                for a,b in [(0,0),(MASK,0),(0,MASK),(7,7),(3,5),(5,3)]:
                    apply=lambda op,x,y: {'+':x+y,'-':x-y,'*':x*y,'^':x^y}[op]&MASK
                    cond={'<':a<b,'==':a==b,'!=':a!=b}[cmp]
                    code=f'fn f(a,b)\nif a {cmp} b\nreturn a {op1} b\nelse\nreturn b {op2} a\nend\nend\nwrite64 f(input64,input64)\nexit 0'
                    run(code,[a,b],[apply(op1,a,b) if cond else apply(op2,b,a)])
        bad=['break\nexit 0','continue\nexit 0','return 1\nexit 0','fn f()\nend\nexit 0','fn f(a)\nif a==0\nreturn 1\nend\nend\nexit 0','fn f(a)\nwhile a!=0\nreturn a\nend\nend\nexit 0','fn f(a)\nwhile a!=0\nbreak\nend\nend\nexit 0','fn f(a)\nif a==0\nreturn 1\nelse\nset a=2\nend\nend\nexit 0','fn f(a)\nreturn a==0\nend\nexit 0','fn f(a)\nbreak\nreturn a\nend\nexit 0','fn f(a)\ncontinue\nreturn a\nend\nexit 0','let break=1\nexit 0','let continue=1\nexit 0','while 1==1\nbreak 1\nend\nexit 0','while 1==1\ncontinue 1\nend\nexit 0','fn f(a)\nreturn a\nwrite64 1\nend\nexit 0']
        for s in bad:
            r=compile_source(s);assert r.returncode==1 and r.stderr and not exe.exists(),(s,r.stderr);count+=1
        print(f'PASS {count} additional v6 cases')
if __name__=='__main__':main()

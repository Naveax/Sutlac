"""Typed function ABI, boolean equality, and effect-safe predicate inlining."""
import os, pathlib, random, struct, subprocess, tempfile
from test_inherited import build, MASK
from test_v7 import main as inherited
ROOT=pathlib.Path(__file__).resolve().parent

def main():
    inherited()
    rng=random.Random(20261207);count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        env=dict(os.environ,PATH='')
        def compile_source(s):
            exe.unlink(missing_ok=True);src.write_text(s)
            return subprocess.run([c,src,'-o',exe,*flags],env=env,capture_output=True,timeout=5)
        def run(s,values,expected,status=0):
            nonlocal count
            r=compile_source(s);assert r.returncode==0,(s,r.stderr)
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',v) for v in expected),b''),(s,values,r.returncode,r.stdout.hex(),expected)
            count+=1
        f='fn less(a:u64,b:u64)->bool\nreturn a<b\nend\nfn same(a:bool,b:bool)->bool\nreturn a==b\nend\nfn select(p:bool,a:u64,b:u64)->u64\nif p\nreturn a\nelse\nreturn b\nend\nend\n'
        for _ in range(128):
            a,b=rng.randrange(1<<64),rng.randrange(1<<64)
            run(f+'let a=input64\nlet b=input64\nlet p:bool=less(a,b)\nlet q:bool=same(p,true)\nwrite64 select(q,a,b)\nwrite64 a\nwrite64 b\nexit 0',[a,b],[min(a,b),a,b])
        for a in [0,1,(1<<63)-1,1<<63,MASK]:
            for b in [0,1,MASK]:
                run(f+'write64 select(less(input64,input64),7,9)\nexit 0',[a,b],[7 if a<b else 9])
        for a in ('true','false'):
            for b in ('true','false'):
                for op in ('==','!='):
                    expected=int((a==b) if op=='==' else (a!=b))
                    run(f+f'let p:bool={a}\nlet q:bool={b}\nwrite64 select(p{op}q,1,0)\nexit 0',[],[expected])
        run('fn truth()->bool\nreturn true\nend\nfn negate(p:bool)->bool\nreturn p==false\nend\n'+f+'write64 select(negate(truth()),1,2)\nexit 0',[],[2])
        run('fn same(a:bool,b:bool)->bool\nreturn a==b\nend\nlet x:bool=true\nlet i=0\nwhile x\nset i=i+1\nset x=same(i<5,true)\nend\nwrite64 i\nexit 0',[],[5])
        run(f+'write64 select(less(input64,input64),input64,input64)\nwrite64 input64\nexit 0',[1,2,7,9,11],[7,11])
        run(f+'write64 select(false,1,input64)\nexit 0',[],[],74)
        run(f+'write64 select(false,1,2%0)\nexit 0',[],[],75)
        run(f+'let p:bool=false\nif p\nwrite64 select(true,1%0,2)\nend\nexit 0',[],[])
        run('fn checked(a:u64,b:u64)->bool\nreturn a%b==0\nend\n'+f+'write64 select(checked(7,0),1,2)\nexit 0',[],[],75)
        run('fn f(a:bool,b:u64,c:bool,d:u64)->bool\nlet v:bool=a!=c\nif v\nreturn b<d\nelse\nreturn false\nend\nend\n'+f+'write64 select(f(true,2,false,3),1,0)\nexit 0',[],[1])
        chain='fn f0(a:bool)->bool\nreturn a==false\nend\n'+''.join(f'fn f{i}(a:bool)->bool\nreturn f{i-1}(a)==false\nend\n' for i in range(1,13))
        run(chain+'let p:bool=true\nif f12(p)\nwrite64 1\nelse\nwrite64 0\nend\nexit 0',[],[0])
        for depth in range(0,45):
            run(f+'write64 '+'1+('*depth+'select(less(input64,input64),7,9)'+')'*depth+'\nexit 0',[1,2],[depth+7])
        run(f+''.join(f'let v{i}={i+1}\n' for i in range(9))+'write64 select(less(v0,v8),v1,v2)\nwrite64 '+'+'.join(f'v{i}' for i in range(9))+'\nexit 0',[],[2,45])
        bad=['fn f(a:bool)->bool\nreturn 1\nend\nexit 0','fn f(a:bool)->u64\nreturn a\nend\nexit 0','fn f(a:bool)->bool\nreturn a+1\nend\nexit 0','fn f(a:bool)->bool\nreturn a<false\nend\nexit 0','fn f(a:bool)->bool\nreturn a\nend\nlet x:bool=f(1)\nexit 0','fn f(a:bool)->bool\nreturn a\nend\nlet x=f(true)\nexit 0','fn f(a:bool)->bool\nreturn a\nend\nwrite64 f(true)\nexit 0','fn f(a:bool)->bool\nreturn a\nend\nexit f(true)','fn f(a:bool)->bool\nif a\nreturn true\nend\nend\nexit 0','fn f(a:bool,b:u64)->bool\nreturn a==b\nend\nexit 0','fn f(a:bool)->bool\nset a=1\nreturn a\nend\nexit 0','fn f(a:u64)->bool\nreturn a\nend\nexit 0']
        for code in bad:
            r=compile_source(code);assert r.returncode==1 and r.stderr and not exe.exists(),(code,r.stderr);count+=1
        print(f'PASS {count} additional v8 cases')
if __name__=='__main__':main()

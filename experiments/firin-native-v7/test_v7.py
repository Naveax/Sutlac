"""Typed local booleans and bounded register-only return-diamond calls."""
import os, pathlib, random, struct, subprocess, tempfile
from test_inherited import build, MASK
from test_v6 import main as inherited
ROOT=pathlib.Path(__file__).resolve().parent

def main():
    inherited()
    rng=random.Random(20261207); count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp); c=p/'firin'; src=p/'case.stc'; exe=p/'case'; build(c)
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
        typed='fn count(n: u64) -> u64\nlet i: u64=0\nlet active: bool=i<n\nwhile active\nset i=i+1\nset active=i<n\nend\nreturn i\nend\nwrite64 count(input64)\nexit 0'
        for n in [0,1,2,100,1000]:run(typed,[n],[n])
        run('let a:bool=true\nlet b:bool=a\nlet c:u64=0\nif b\nset c=1\nend\nset b=false\nif b\nset c=2\nend\nwrite64 c\nexit 0',[],[1])
        run('let x=0\nif false\nset x=1%0\nelse\nset x=7\nend\nwrite64 x\nexit 0',[],[7])
        run('let x:bool=true\nlet n=0\nwhile x\nset n=n+1\nset x=n<5\nend\nwrite64 n\nexit 0',[],[5])
        run('fn f(a:u64,b:u64)->u64\nlet x:bool=a<b\nif x\nreturn a+b\nend\nreturn a^b\nend\nwrite64 f(1,2)\nexit 0',[],[3])
        run('fn f(a)\nlet x:bool=a<3\nif x\nreturn a+1\nend\nreturn a*2\nend\nlet x:bool=true\nlet y=f(10)\nif x\nwrite64 y\nend\nexit 0',[],[20])
        # Exercise all condition and arithmetic combinations, literal operands,
        # swapped/duplicated parameter uses, and values near unsigned boundaries.
        leaves=['a','b','0','1','4294967296','9223372036854775808',str(MASK)]
        ops=['+','-','*','^']; cmps=['<','==','!=']
        for k in range(240):
            a,b=(rng.randrange(1<<64) for _ in range(2))
            if k%4==0:a=[0,1,(1<<63)-1,1<<63,MASK][k%5]
            if k%5==0:b=[0,1,(1<<63)-1,1<<63,MASK][k%5]
            l,r,t,u,v,w=(rng.choice(leaves) for _ in range(6));cmp=rng.choice(cmps);o1,o2=rng.choice(ops),rng.choice(ops)
            def value(x):return a if x=='a' else b if x=='b' else int(x)
            def calc(x,y,op):return {'+':x+y,'-':x-y,'*':x*y,'^':x^y}[op]&MASK
            x,y=value(l),value(r);choose={'<':x<y,'==':x==y,'!=':x!=y}[cmp]
            want=calc(value(t),value(u),o1) if choose else calc(value(v),value(w),o2)
            f=f'fn f(a,b)\nif {l}{cmp}{r}\nreturn {t}{o1}{u}\nelse\nreturn {v}{o2}{w}\nend\nend\n'
            run(f+'let a=input64\nlet b=input64\nwrite64 f(a,b)\nwrite64 a\nwrite64 b\nexit 0',[a,b],[want,a,b])
        f='fn choose(a,b)\nif a<9223372036854775808\nreturn a+b\nelse\nreturn a^b\nend\nend\n'
        for a in [0,1,(1<<63)-1,1<<63,(1<<63)+1,MASK]:
            for b in [0,1,MASK]:run(f+'write64 choose(input64,input64)\nexit 0',[a,b],[(a+b if a<1<<63 else a^b)&MASK])
        run(f+'write64 choose(input64,input64)\nwrite64 input64\nexit 0',[7,9,11],[16,11])
        run(f+'write64 choose(input64,input64)\nexit 0',[7],[],74)
        run(f+'write64 choose(1,2%0)\nexit 0',[],[],75)
        run(f+'fn outer(a,b)\nreturn choose(a,b)+a\nend\nwrite64 outer(7,9)\nexit 0',[],[23])
        for d in range(12):run(f+'write64 '+'1+('*d+'choose(input64,input64)'+')'*d+'\nexit 0',[7,9],[16+d])
        # Pool and register preservation across fast and general call paths.
        run(f+''.join(f'let v{i}={i+1}\n' for i in range(9))+'write64 choose(v0,v8)\nwrite64 '+'+'.join(f'v{i}' for i in range(9))+'\nexit 0',[],[10,45])
        run('fn f(a,b)\nif a<b\nreturn a%b\nelse\nreturn a+b\nend\nend\nwrite64 f(1,0)\nexit 0',[],[1])
        bad=['let a:bool=1\nexit 0','let a:u64=true\nexit 0','let a:bool=true\nset a=0\nexit 0','let a:u64=0\nset a=false\nexit 0','let a:bool=true\nwrite64 a\nexit 0','let a:bool=true\nexit a','let a:bool=true\nwrite64 a+1\nexit 0','let a:bool=true\nif a==true\nend\nexit 0','let a:bool=true\nlet b=a\nexit 0','let a:i64=0\nexit 0','fn f(a:bool)\nreturn 1\nend\nexit 0','fn f()->bool\nreturn true\nend\nexit 0','fn f(a:u64)->u64\nreturn false\nend\nexit 0','fn f(a:u64)->u64\nreturn a\nend\nwrite64 f(true)\nexit 0','let true=1\nexit 0','let bool=1\nexit 0','let u64=1\nexit 0','let a:u64=1\nif a\nend\nexit 0']
        for s in bad:
            r=compile_source(s);assert r.returncode==1 and r.stderr and not exe.exists(),(s,r.stderr);count+=1
        print(f'PASS {count} additional v7 cases')
if __name__=='__main__':main()

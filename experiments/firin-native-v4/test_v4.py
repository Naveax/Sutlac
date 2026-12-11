"""Multi-statement functions, nested native calls and initialization boundaries."""
import os, pathlib, random, struct, subprocess, tempfile
from test_inherited import build, MASK
from test_v3 import main as inherited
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
        def positive(s,values,expected,status=0):
            nonlocal count
            r=compile_source(s); assert r.returncode==0,(s,r.stderr)
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',v) for v in expected),b''),(s,values,r.returncode,r.stdout.hex(),expected)
            count+=1
        nested=(ROOT/'nested.stc').read_text()
        for n in [0,1,2,7,100,1000]+[rng.randrange(1000) for _ in range(40)]:
            x=1
            for i in range(n):x=((x^i)*6364136223846793005+1)&MASK
            positive(nested,[n],[x])
        funcs='fn leaf(a,b)\nlet r = a+b\nset a = b\nreturn r*a\nend\nfn choose(a,b)\nlet x=0\nif a<b\nset x=leaf(a,b)\nelse\nset x=leaf(b,a)\nend\nreturn x+a\nend\n'
        for _ in range(100):
            a,b=(rng.randrange(1<<64) for _ in range(2))
            v=((a+b)*max(a,b)+a)&MASK
            positive(funcs+'let a=input64\nlet b=input64\nwrite64 choose(a,b)\nwrite64 a\nwrite64 b\nexit 0',[a,b],[v,a,b])
        chain='fn f0(a)\nreturn a+1\nend\n'+''.join(f'fn f{i}(a)\nlet x=f{i-1}(a)\nreturn x+1\nend\n' for i in range(1,16))
        positive(chain+'write64 f15(input64)\nexit 0',[MASK],[15])
        for d in range(45):
            positive(funcs+'write64 '+'1+('*d+'choose(input64,input64)'+')'*d+'\nexit 0',[1,2],[7+d])
        s='fn nine(a,b,c,d)\n'+''.join(f'let v{i}={i+1}\n' for i in range(5))+'return a+b+c+d+v0+v1+v2+v3+v4\nend\n'
        s+='fn wrap(a)\nlet x=nine(a,2,3,4)\nreturn x+a\nend\n'+''.join(f'let v{i}={i+1}\n' for i in range(9))+'write64 wrap(v0)\nwrite64 '+ '+'.join(f'v{i}' for i in range(9))+'\nexit 0'
        positive(s,[],[26,45])
        s='fn rem(a,b)\nreturn a%b\nend\nfn safe(a,b)\nlet x=0\nif b!=0\nset x=rem(a,b)\nend\nreturn x\nend\nwrite64 safe(input64,input64)\nexit 0'
        positive(s,[99,0],[0]);positive(s,[99,7],[1])
        positive('fn a(x)\nreturn x%0\nend\nfn b(x)\nreturn a(x)\nend\nwrite64 b(7)\nexit 0',[],[],75)
        bad=['fn f(a)\nwhile a!=0\nlet b=1\nend\nreturn a\nend\nexit 0','fn f(a)\nif a==0\nreturn 1\nend\nreturn 2\nend\nexit 0','fn f(a)\nwrite64 a\nreturn a\nend\nexit 0','fn f(a)\nexit a\nend\nexit 0','fn f(a)\nlet x=x\nreturn x\nend\nexit 0','fn f(a)\nlet x=1==1\nreturn x\nend\nexit 0','fn f(a)\nlet x=1\nset x=f(a)\nreturn x\nend\nexit 0','fn f(a)\nlet x=g(a)\nreturn x\nend\nfn g(a)\nreturn a\nend\nexit 0','fn f(a)\nlet x=0\nif a\nset x=1\nend\nreturn x\nend\nexit 0','fn f(a)\nlet x=1\nset x=2\nend\nexit 0','fn f(a)\nlet x=1\nlet x=2\nreturn x\nend\nexit 0']
        for s in bad:
            r=compile_source(s); assert r.returncode==1 and r.stderr and not exe.exists(),(s,r.stderr);count+=1
        print(f'PASS {count} additional v4 cases')
if __name__=='__main__':main()

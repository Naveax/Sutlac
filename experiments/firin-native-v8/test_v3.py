"""Native leaf calls, argument evaluation, ABI preservation, and rejection tests."""
import os, pathlib, random, struct, subprocess, tempfile
from test_inherited import build, MASK
from test_v2 import main as inherited
ROOT=pathlib.Path(__file__).resolve().parent
ADD='fn add(a,b)\nreturn a + b\nend\n'

def main():
    inherited()
    rng=random.Random(20261206); count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp); c=p/'firin'; src=p/'test.stc'; exe=p/'test';build(c)
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        env=dict(os.environ,PATH='')
        def compile_source(s):
            exe.unlink(missing_ok=True);src.write_text(s)
            return subprocess.run([c,src,'-o',exe,*flags],env=env,capture_output=True,timeout=5)
        def positive(s,values,expected,status=0):
            nonlocal count
            r=compile_source(s);assert r.returncode==0,(s,r.stderr)
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',x) for x in values),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',x) for x in expected),b''),(s,r.returncode,r.stdout.hex(),expected)
            count+=1
        positive(ADD+'write64 add(input64,input64)\nexit 0',[MASK,2],[1])
        positive('fn one()\nreturn 1\nend\nwrite64 one() + one()\nexit 0',[],[2])
        positive('fn f(a,b,c,d)\nreturn (a-b)*c ^ d\nend\nwrite64 f(7,2,3,9)\nexit 0',[],[6])
        positive(ADD+'write64 add(add(input64,input64),add(input64,input64))\nexit 0',[1,2,4,8],[15])
        positive('fn sub(a,b)\nreturn a-b\nend\nwrite64 sub(input64,input64)\nexit 0',[5,9],[MASK-3])
        positive('fn rem(a,b)\nreturn a%b\nend\nwrite64 rem(1,0)\nexit 0',[],[],75)
        positive('fn rem(a,b)\nreturn a%b\nend\nif 1==0\nwrite64 rem(1,0)\nend\nexit 0',[],[])
        positive('fn f(a)\nreturn '+'1 + ('*60+'a'+')'*60+'\nend\nwrite64 f(5)\nexit 0',[],[65])
        for depth in range(0,45):
            positive(ADD+'write64 '+'1 + ('*depth+'add(input64,input64)'+')'*depth+'\nexit 0',[3,8],[depth+11])
        for op in ['+','-','*','^','%']:
            for _ in range(40):
                a,b=rng.randrange(1<<64),rng.randrange(1,1<<64)
                value={'+':a+b,'-':a-b,'*':a*b,'^':a^b,'%':a%b}[op]&MASK
                positive(f'fn f(a,b)\nreturn a {op} b\nend\nlet x = input64\nlet y = input64\nwrite64 f(x,y)\nwrite64 x\nwrite64 y\nexit 0',[a,b],[value,a,b])
        positive(ADD+''.join(f'let v{i} = {i+1}\n' for i in range(9))+'write64 add(v0,v8) + '+'+'.join(f'v{i}' for i in range(9))+'\nexit 0',[],[55])
        for n in [0,1,2,7,100,10000]:
            x=1
            for i in range(n):x=((x^i)*6364136223846793005+1)&MASK
            positive((ROOT/'function.stc').read_text(),[n],[x])
        bad=['fn f(a,a)\nreturn a\nend\nexit 0','fn f(a,b,c,d,e)\nreturn a\nend\nexit 0','fn f(a)\nreturn input64\nend\nexit 0','fn f(a)\nreturn f(a)\nend\nexit 0','fn f(a)\nreturn a==1\nend\nexit 0','fn f(a)\nreturn z\nend\nexit 0',ADD+'write64 add(1)\nexit 0',ADD+'write64 add(1,2,3)\nexit 0',ADD+'write64 add(1==1,2)\nexit 0',ADD+'let add=1\nexit 0',ADD+ADD+'exit 0','write64 unknown(1)\nexit 0','fn fn()\nreturn 1\nend\nexit 0','fn f(a)\nreturn a\nexit 0','fn f(a)\nreturn g(a)\nend\nfn g(a)\nreturn a\nend\nexit 0',''.join(f'fn f{i}()\nreturn 1\nend\n' for i in range(17))+'exit 0']
        for s in bad:
            r=compile_source(s);assert r.returncode==1 and r.stderr and not exe.exists(),(s,r.stderr);count+=1
        print(f'PASS {count} additional v3 cases')
if __name__=='__main__':main()

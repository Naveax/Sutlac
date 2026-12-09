"""Symbolic inlining, effect preservation, branch remapping and pool isolation."""
import os, pathlib, random, struct, subprocess, tempfile
from test_inherited import build, MASK
from test_v4 import main as inherited
ROOT=pathlib.Path(__file__).resolve().parent

def main():
    inherited()
    rng=random.Random(20261206); count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp); c=p/'firin'; src=p/'case.stc'; exe=p/'case'; build(c)
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        env=dict(os.environ,PATH='')
        def run(s,values,expected,status=0):
            nonlocal count
            exe.unlink(missing_ok=True);src.write_text(s)
            r=subprocess.run([c,src,'-o',exe,*flags],env=env,capture_output=True,timeout=5)
            assert r.returncode==0,(s,r.stderr)
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',v) for v in expected),b''),(s,values,r.returncode,r.stdout.hex(),expected)
            count+=1
        f='fn mix(a,b)\nlet x=a^b\nset x=x*33+17\nreturn x+a\nend\n'
        for _ in range(100):
            a,b=rng.randrange(1<<64),rng.randrange(1<<64)
            run(f+'let a=input64\nlet b=input64\nwrite64 mix(a,b)\nwrite64 a\nwrite64 b\nexit 0',[a,b],[((a^b)*33+17+a)&MASK,a,b])
        for a,b in [(0,0),(1,2),(2,1),(MASK,0),(0,MASK)]:
            run(f+'let a=input64\nlet b=input64\nlet x=0\nif a<b\nset x=mix(a,b)\nelse\nset x=mix(b,a)\nend\nwrite64 x\nexit 0',[a,b],[((a^b)*33+17+min(a,b))&MASK])
        # Unused and duplicated parameters may never remove or duplicate I/O.
        run('fn drop(a,b)\nreturn a\nend\nwrite64 drop(input64,input64)\nwrite64 input64\nexit 0',[1,2,3],[1,3])
        run('fn twice(a)\nreturn a+a\nend\nwrite64 twice(input64)\nwrite64 input64\nexit 0',[9,7],[18,7])
        run('fn drop(a,b)\nreturn a\nend\nwrite64 drop(1,input64)\nexit 0',[],[],74)
        run('fn drop(a,b)\nreturn a\nend\nwrite64 drop(1,2%0)\nexit 0',[],[],75)
        run('fn f(a)\nlet x=a%0\nreturn 1\nend\nwrite64 f(5)\nexit 0',[],[],75)
        run('fn constant()\nreturn 7\nend\nlet n=0\nwhile n<constant()\nset n=n+1\nend\nwrite64 n\nexit 0',[],[7])
        # Deep caller stack: template expansion must fall back rather than overflow.
        for d in range(56,62):
            run(f+'write64 '+'1+('*d+'mix(2,3)'+')'*d+'\nexit 0',[],[52+d])
        # Caller and callee have different pooled literals in overlapping register slots.
        q='fn work(n)\nlet i=0\nlet x=1\nwhile i<n\nset x=x*6364136223846793005+1\nset i=i+1\nend\nreturn x\nend\nlet n=input64\nlet i=0\nlet x=1\nwhile i<n\nset x=x*2862933555777941757+work(3)\nset i=i+1\nend\nwrite64 x\nexit 0'
        k=1
        for _ in range(3):k=(k*6364136223846793005+1)&MASK
        for n in [0,1,2,17,1000]:
            x=1
            for _ in range(n):x=(x*2862933555777941757+k)&MASK
            run(q,[n],[x])
        # Symbolic substitution across multiple earlier functions and a local mutation.
        run('fn a(x)\nreturn x+3\nend\nfn b(x)\nlet y=a(x)\nset x=x*2\nreturn y+x\nend\nlet v=input64\nwrite64 b(v)\nexit 0',[7],[24])
        # Bounded exponential expansion: compiler must retain calls when template limit exceeded.
        chain='fn f0(a)\nreturn a+a\nend\n'+''.join(f'fn f{i}(a)\nlet x=f{i-1}(a)\nreturn x+x\nend\n' for i in range(1,16))
        run(chain+'let x=input64\nwrite64 f15(x)\nexit 0',[3],[3*65536])
        print(f'PASS {count} additional v5 cases')
if __name__=='__main__':main()

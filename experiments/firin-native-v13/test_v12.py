"""Fixed-size u64 arrays: bounds, initialization, effects, and guarded access proof."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v11 import main as inherited
R=pathlib.Path(__file__).resolve().parent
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
        for length in (1,2,7,64,4096):
            for idx in (0,length-1,length,MASK):
                run(f'array a[{length}]\nwrite64 a[input64]\nexit 0',[idx],[0] if idx<length else [],0 if idx<length else 76)
                run(f'array a[{length}]\nset a[input64]=input64\nwrite64 a[{length-1}]\nexit 0',[idx,MASK],[MASK if idx==length-1 else 0] if idx<length else [],0 if idx<length else 76)
        for _ in range(120):
            length=rng.randrange(1,65);i=rng.randrange(length);j=rng.randrange(length);x=rng.randrange(1<<64);y=rng.randrange(1<<64)
            a=[0]*length;a[i]=x;a[j]=y
            run(f'array a[{length}]\nlet i=input64\nlet j=input64\nset a[i]=input64\nset a[j]=input64\nwrite64 a[i]\nwrite64 a[j]\nwrite64 a[0]\nexit 0',[i,j,x,y],[a[i],a[j],a[0]])
        for n in (1,3,7,64,4096):
            run(f'array a[{n}]\narray b[{n}]\nlet i=0\nlet total=0\nwhile i<{n}\nset a[i]=i*7\nset b[i]=a[i]+1\nset total=total+b[i]\nset i=i+1\nend\nwrite64 total\nwrite64 a[{n-1}]\nexit 0',[],[7*n*(n-1)//2+n,(n-1)*7])
        run('array a[4096]\narray b[4096]\narray c[4096]\narray d[4096]\nset a[4095]=1\nset b[0]=2\nset c[4095]=3\nset d[4095]=4\nwrite64 a[4095]+b[0]+c[4095]+d[4095]\nwrite64 d[0]\nexit 0',[],[10,0])
        run('fn f(x)\nreturn x*3+1\nend\narray a[3]\nlet i=input64\nset a[i]=f(7)\nwrite64 f(a[i])+a[i]\nexit 0',[2],[89])
        for depth in range(0,50):
            run('array a[3]\nlet i=input64\nset a[i]=7\nwrite64 '+'1+('*depth+'a[i]'+')'*depth+'\nexit 0',[2],[depth+7])
        # All nine local registers (including r12) used as indices.
        for v in range(9):
            run('array a[10]\n'+''.join(f'let v{k}={k}\n' for k in range(9))+f'set a[v{v}]=42\nwrite64 a[v{v}]\nexit 0',[],[42])
        # Proof must not drop checks for arithmetic-derived indices,
        # undersized arrays, modified counters, or interior control edges.
        run('array a[4]\nlet i=0\nwhile i<4\nset a[i+1]=7\nset i=i+1\nend\nexit 0',[],[],76)
        run('array a[4]\nlet i=0\nwhile i<4\nwrite64 a[i+1]\nset i=i+1\nend\nexit 0',[],[0,0,0],76)
        run('array a[3]\nlet i=0\nwhile i<4\nset a[i]=1\nset i=i+1\nend\nexit 0',[],[],76)
        run('array a[3]\nlet i=0\nwhile i<3\nset i=3\nwrite64 a[i]\nend\nexit 0',[],[],76)
        run('array a[3]\nlet i=0\nwhile i<3\nif i==1\nset i=3\nend\nset a[i]=1\nset i=i+1\nend\nexit 0',[],[],76)
        run('array a[2]\nlet i=0\nwhile i<2\nif i==0\nset i=1\ncontinue\nend\nset a[i]=5\nset i=i+1\nend\nwrite64 a[1]\nexit 0',[],[5])
        run('array a[2]\nlet i=2\nwhile i<2\nwrite64 a[i]\nend\nwrite64 1\nexit 0',[],[1])
        run('array a[2]\nset a[input64]=input64\nwrite64 input64\nwrite64 a[0]\nexit 0',[0,7,9],[9,7])
        run('array a[2]\nset a[input64]=input64\nexit 0',[2],[],74)
        run('array a[2]\nset a[2]=1%0\nexit 0',[],[],75)
        run('array a[2]\nlet x=a[1]\nwrite64 x\nexit 0',[],[0])
        run('array a[2]\nlet x=a[2]\nexit 0',[],[],76)
        for rounds in (0,1,2,7,30):
            a=[i*3+rounds for i in range(4096)];total=0
            for r in range(rounds):
                for i in range(len(a)):a[i]=(a[i]*3+r)&MASK;total=(total+a[i])&MASK
            run((R/'array.stc').read_text(),[rounds],[total])
        bad=['array a[0]\nexit 0','array a[4097]\nexit 0','array a[18446744073709551616]\nexit 0','array a[input64]\nexit 0','array a[1+2]\nexit 0','array a[1]\narray a[2]\nexit 0','array a[1]\nlet a=1\nexit 0','array a[1]\nwrite64 a\nexit 0','array a[1]\nset a=1\nexit 0','array a[1]\nwrite64 a[true]\nexit 0','array a[1]\nset a[0]=false\nexit 0','array a[1]\nset a[u8(0)]=1\nexit 0','array a[1]\nset b[0]=1\nexit 0','let x=1\narray a[1]\nexit 0','fn f()\narray a[2]\nreturn 0\nend\nexit 0','fn f()\nreturn a[0]\nend\narray a[2]\nexit 0','fn a()\nreturn 0\nend\narray a[1]\nexit 0','array a[1]\narray b[1]\narray c[1]\narray d[1]\narray e[1]\nexit 0']
        for s in bad:
            r=compile_source(s);assert r.returncode==1 and r.stderr and not exe.exists(),(s,r.stderr);count+=1
        print(f'PASS {count} additional v12 cases')
if __name__=='__main__':main()

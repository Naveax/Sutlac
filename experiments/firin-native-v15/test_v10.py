"""Affine-loop composition: differential checks, boundaries and conservative fallback."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v9 import main as inherited

def matrix_result(x,a,b,count,mask):
    # Independent 2x2 matrix product over the unsigned ring.
    def mul(m,n):
        return tuple(sum(m[2*i+k]*n[2*k+j] for k in range(2))&mask for i in range(2) for j in range(2))
    m=(a&mask,b&mask,0,1);r=(1,0,0,1)
    while count:
        if count&1:r=mul(r,m)
        m=mul(m,m);count>>=1
    return (r[0]*x+r[1])&mask

def main():
    inherited()
    rng=random.Random(20261207);count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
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
        def source(t,a,b,form):
            expr={'add':f'x+{t}({b})','sub':f'x-{t}({b})','mul':f'x*{t}({a})','affine':f'x*{t}({a})+{t}({b})','minus':f'x*{t}({a})-{t}({b})'}[form]
            return f'let n=input64\nlet i=input64\nlet x:{t}={t}(input64)\nlet keep=123456789\nwhile i<n\nset x={expr}\nset i=i+1\nend\nwrite64 u64(x)\nwrite64 i\nwrite64 n\nwrite64 keep\nexit 0'
        def coefficients(a,b,form):
            return {'add':(1,b),'sub':(1,-b),'mul':(a,0),'affine':(a,b),'minus':(a,-b)}[form]
        forms=('add','sub','mul','affine','minus')
        for bits in (8,16,32,64):
            t=f'u{bits}';mask=(1<<bits)-1
            for j in range(60):
                a,b,x=(rng.randrange(1<<64) for _ in range(3));form=forms[j%len(forms)]
                i=rng.randrange(50);n=rng.randrange(150)
                if j<10:a=[0,1,mask,mask+1 if bits<64 else 0,2][j%5]
                if 10<=j<20:i=MASK-rng.randrange(100);n=MASK-rng.randrange(100)
                aa,bb=coefficients(a,b,form);value=x&mask;steps=max(0,n-i)
                for _ in range(steps):value=(aa*value+bb)&mask
                assert value==matrix_result(x,aa,bb,steps,mask)
                run(source(t,a,b,form),[n,i,x],[value,max(n,i),n,123456789])
            if '--no-opt' not in flags:
                # Runtime-dependent huge counts. A scalar loop cannot complete
                # within the execution timeout. Test all widths and shapes.
                for j in range(25):
                    a,b,x=(rng.randrange(1<<64) for _ in range(3));form=forms[j%len(forms)]
                    i=rng.randrange(1<<32);n=[MASK,1<<63,(1<<40)+19,1<<32,1<<62][j%5]
                    if j<5:a=1
                    aa,bb=coefficients(a,b,form)
                    run(source(t,a,b,form),[n,i,x],[matrix_result(x,aa,bb,n-i,mask),n,n,123456789])
            f=f'fn work(n:u64,i:u64,x:{t})->{t}\nwhile i<n\nset x=x*{t}(17)-{t}(9)\nset i=i+1\nend\nreturn x\nend\nwrite64 u64(work(input64,input64,{t}(input64)))\nexit 0'
            n=MASK if '--no-opt' not in flags else 91;i=12;x=MASK
            run(f,[n,i,x],[matrix_result(x,17,-9,n-i,mask)])
        # Unmatched shapes must retain their actual scalar semantics.
        run('let n=4\nlet i=0\nlet x=1\nwhile i<n\nset x=x*3+2\nwrite64 x\nset i=i+1\nend\nwrite64 i\nexit 0',[],[5,17,53,161,4])
        run('let n=4\nlet i=0\nlet x=1\nwhile i<n\nset x=x*3+2\nset i=i+2\nend\nwrite64 x\nwrite64 i\nexit 0',[],[17,4])
        run('let n=4\nlet i=0\nlet x=1\nwhile i<n\nset x=x*3+2\nset n=n-1\nset i=i+1\nend\nwrite64 x\nwrite64 i\nwrite64 n\nexit 0',[],[17,2,2])
        run('let n=4\nlet i=0\nlet x=1\nwhile i<n\nset x=x%0\nset i=i+1\nend\nexit 0',[],[],75)
        run('let n=0\nlet i=0\nlet x=1\nwhile i<n\nset x=x%0\nset i=i+1\nend\nwrite64 x\nexit 0',[],[1])
        run('let n=3\nlet i=0\nlet x=0\nwhile i<n\nset x=input64\nset i=i+1\nend\nwrite64 x\nexit 0',[1,2,3],[3])
        run('let n=6\nlet i=0\nlet x=0\nwhile i<n\nif i==2\nbreak\nend\nset x=x+3\nset i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0',[],[6,2])
        run('let n=5\nlet i=0\nlet x=1\nwhile i<n\nset x=x+i\nset i=i+1\nend\nwrite64 x\nexit 0',[],[11])
        run('let n=5\nlet i=0\nwhile i<n\nset i=i+1\nset i=i+1\nend\nwrite64 i\nexit 0',[],[6])
        run('let n=5\nlet i:u8=u8(0)\nlet bound:u8=u8(n)\nlet x:u8=u8(1)\nwhile i<bound\nset x=x*u8(3)+u8(1)\nset i=i+u8(1)\nend\nwrite64 u64(x)\nwrite64 u64(i)\nexit 0',[],[108,5])
        run('let n=3\nlet i=0\nlet x=1\nlet y=1\nwhile i<n\nset x=x*3+2\nset y=y+x\nset i=i+1\nend\nwrite64 x\nwrite64 y\nexit 0',[],[53,76])
        run('let n=3\nlet i=0\nlet x=1\nwhile i<n\nset x=x*3+2\nset i=i+1\nend\nset i=0\nwhile i<n\nset x=x*5-1\nset i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0',[],[6594,3])
        # Enter the same optimized inner loop multiple times via outer CFG.
        run('let n=3\nlet i=0\nlet j=0\nlet x=1\nwhile i<n\nset j=0\nwhile j<n\nset x=x*3+2\nset j=j+1\nend\nset i=i+1\nend\nwrite64 x\nwrite64 j\nexit 0',[],[39365,3])
        print(f'PASS {count} additional v10 cases')
if __name__=='__main__':main()

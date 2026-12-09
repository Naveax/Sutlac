"""Closed-form counter sums, full-width boundaries, and effect-safe fallback."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v10 import main as inherited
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
        for j in range(200):
            a,b,x=(rng.randrange(1<<64) for _ in range(3))
            i=rng.randrange(80);n=rng.randrange(120)
            if j%5==0:i=MASK-rng.randrange(100);n=MASK-rng.randrange(100)
            op='+' if j%2 else '-';op2='+' if j%3 else '-'
            expr='x'+op+'i'+(f'*{a}' if j%4 else '')+(op2+str(b) if j%7 else '')
            aa=(a if j%4 else 1)*(1 if op=='+' else -1);bb=b*(1 if op2=='+' else -1) if j%7 else 0
            k=max(0,n-i);want=(x+aa*(k*i+k*(k-1)//2)+bb*k)&MASK
            scalar=x
            for v in range(i,n):scalar=(scalar+aa*v+bb)&MASK
            assert scalar==want
            run(f'let n=input64\nlet i=input64\nlet x=input64\nwhile i<n\nset x={expr}\nset i=i+1\nend\nwrite64 x\nwrite64 i\nwrite64 n\nexit 0',[n,i,x],[want,max(i,n),n])
        if '--no-opt' not in flags:
            for j in range(100):
                a,b,x=(rng.randrange(1<<64) for _ in range(3));i=rng.randrange(1<<32)
                n=[MASK,1<<63,(1<<63)+1,1<<40,(1<<40)+1][j%5];k=n-i
                expr=f'x-i*{a}+{b}';want=(x-a*(k*i+k*(k-1)//2)+b*k)&MASK
                run(f'let n=input64\nlet i=input64\nlet x=input64\nwhile i<n\nset x={expr}\nset i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0',[n,i,x],[want,n])
        for bits in (8,16,32,64):
            t=f'u{bits}';mask=(1<<bits)-1
            for a in (0,1):
                for n,i in [(0,0),(4,9),(9,4),(MASK,MASK-2),(100,0)]:
                    b=MASK;x=MASK-8;k=max(0,n-i);want=x&mask if not k else b&mask if a==0 else (x+b*k)&mask
                    run(f'let n=input64\nlet i=input64\nlet x:{t}={t}(input64)\nwhile i<n\nset x=x*{t}({a})+{t}({b})\nset i=i+1\nend\nwrite64 u64(x)\nwrite64 i\nexit 0',[n,i,x],[want,max(i,n)])
        # Sums inside callees, repeated entry, observable effects and unsupported shapes.
        run('fn sum(n,i,x)\nwhile i<n\nset x=x+i*7-3\nset i=i+1\nend\nreturn x\nend\nwrite64 sum(10,3,5)+sum(2,0,0)\nexit 0',[],[279])
        run('let n=3\nlet i=0\nlet x=0\nwhile i<n\nset x=x+i\nwrite64 x\nset i=i+1\nend\nexit 0',[],[0,1,3])
        run('let n=3\nlet i=0\nlet x=0\nwhile i<n\nset x=x+i*i\nset i=i+1\nend\nwrite64 x\nexit 0',[],[5])
        run('let n=3\nlet i=0\nlet x=0\nwhile i<n\nset x=x+i\nset n=n-1\nset i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0',[],[1,2])
        print(f'PASS {count} additional v11 cases')
if __name__=='__main__':main()

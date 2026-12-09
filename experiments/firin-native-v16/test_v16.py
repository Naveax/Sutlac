"""Nested affine map/reduction composition, independent matrix oracle and fallback."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v15 import main as inherited

def transform(a,b,c,r,k,x):
    # Generic homogeneous 4x4 reference, not the compiler's seven-coefficient recurrence.
    m=((a,b,0,c),(0,1,0,1),(a,b,1,c),(0,0,0,1))
    v=(x,r,0,1)
    while k:
        if k&1:v=tuple(sum(m[i][j]*v[j] for j in range(4))&MASK for i in range(4))
        k>>=1
        m=tuple(tuple(sum(m[i][j]*m[j][h] for j in range(4))&MASK for h in range(4)) for i in range(4))
    return v[0],v[2]

def main():
    inherited()
    rng=random.Random(20261207);count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        env=dict(os.environ,PATH='')
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        def execute(s,values,mode):
            exe.unlink(missing_ok=True);src.write_text(s)
            q=subprocess.run([c,src,'-o',exe,*mode],env=env,capture_output=True,timeout=5)
            assert q.returncode==0,(s,q.stderr)
            q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            return (q.returncode,q.stdout,q.stderr)
        def run(s,values,want,status=0,huge=False):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v) for v in want),b'')
            modes=[flags,['--no-vector']] if huge else [flags,['--no-compose'],['--no-compose','--sse2'],['--no-opt']]
            for mode in modes:
                result=execute(s,values,mode)
                assert result==expected,(s,values,mode,result,expected)
            count+=1
        for k in range(160):
            length=[1,2,7,16,31,33,64,65][k%8];bound=rng.randrange(1,length+1)
            start=rng.randrange(20);end=rng.randrange(40)
            if k%5==0:start=MASK-rng.randrange(40);end=MASK-rng.randrange(40)
            huge=k%7==0 and '--no-opt' not in flags
            if huge:start=rng.randrange(1<<32);end=[MASK,1<<63,(1<<63)+1,1<<40][k%4]
            steps=max(0,end-start)
            m=rng.choice([0,1,2,3,5,7,9,MASK,1<<63,(1<<63)+1,rng.randrange(1<<64)])
            seed,bias,initial=(rng.randrange(1<<64) for _ in range(3))
            sub=k%2==0;kind=k%4
            b=0;d=0;expr=f'a[i]*{m}'
            if kind==0:expr+=('-' if sub else '+')+'r';b=-1 if sub else 1
            if kind==1:expr+=('-' if sub else '+')+'bias';d=-bias if sub else bias
            if kind==2:expr+=('-' if sub else '+')+str(bias);d=-bias if sub else bias
            s=f'array a[{length}]\narray other[2]\nlet r=input64\nlet endn=input64\nlet i=0\nlet bias=input64\nlet seed=input64\nlet total=input64\nwhile i<{length}\nset a[i]=seed+i\nset i=i+1\nend\nset other[1]=bias\nset i=777\nwhile r<endn\nset i=0\nwhile i<{bound}\nset a[i]={expr}\nset total=total+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 total\nwrite64 r\nwrite64 i\nwrite64 endn\nwrite64 seed\nwrite64 other[1]\n'
            s+=''.join(f'write64 a[{j}]\n' for j in range(length))+'exit 0'
            wanted=initial
            a=[(seed+j)&MASK for j in range(length)]
            for j in range(bound):
                a[j],added=transform(m,b,d,start,steps,a[j]);wanted=(wanted+added)&MASK
            run(s,[start,end,bias,seed,initial],[wanted,max(start,end),bound if steps else 777,end,seed,bias,*a],huge=huge)
        # Rotate register assignments; no overlap with workspace or caller locals.
        for k in range(9):
            r,lim,i,t=(f'v{(k+j)%9}' for j in range(4))
            lets=''.join(f'let v{j}={7 if f"v{j}"==lim else 0}\n' for j in range(9))
            s='array a[5]\n'+lets+f'while {r}<{lim}\nset {i}=0\nwhile {i}<5\nset a[{i}]=a[{i}]*7+{r}\nset {t}={t}+a[{i}]\nset {i}={i}+1\nend\nset {r}={r}+1\nend\nwrite64 {t}\nwrite64 {i}\nwrite64 {r}\nwrite64 a[4]\nexit 0'
            x,summed=transform(7,1,0,0,7,0)
            run(s,[],[(summed*5)&MASK,5,7,x])
        # Reject observable intermediate effects, nonrectangular and unsafe bounds.
        run('array a[2]\nlet r=0\nlet n=3\nlet i=0\nlet total=0\nwhile r<n\nset i=0\nwhile i<2\nset a[i]=a[i]+r\nwrite64 a[i]\nset total=total+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 total\nexit 0',[],[0,0,1,1,3,3,8])
        run('array a[2]\nlet r=0\nlet n=2\nlet i=0\nlet total=0\nwhile r<n\nset i=0\nwhile i<3\nset a[i]=a[i]+r\nset total=total+a[i]\nset i=i+1\nend\nset r=r+1\nend\nexit 0',[],[],76)
        run('array a[2]\nlet r=0\nlet n=3\nlet i=0\nlet total=1\nwhile r<n\nset i=0\nwhile i<2\nset a[i]=a[i]+total\nset total=total+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 total\nexit 0',[],[101])
        # Exact state across two composed regions and ordinary function call.
        s='fn f(a,b)\nreturn a+b\nend\narray a[3]\nlet r=0\nlet n=5\nlet i=0\nlet total=0\n'
        loop='while r<n\nset i=0\nwhile i<3\nset a[i]=a[i]*5+r\nset total=total+a[i]\nset i=i+1\nend\nset r=r+1\nend\n'
        s+=loop+'set r=0\n'+loop+'write64 f(total,a[2])\nwrite64 a[0]\nexit 0'
        x,t=transform(5,1,0,0,5,0);y,u=transform(5,1,0,0,5,x)
        run(s,[],[((t+u)*3+y)&MASK,y])
        print(f'PASS {count} additional v16 differential cases')
if __name__=='__main__':main()

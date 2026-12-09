"""V101 compact affine recurrence: independent matrix power and native oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v100'))
from fixtures import fixture
MASK=(1<<64)-1
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def build(path,old=False):
    source=R.parent/'firin-native-v99'/'firin_v99.c' if old else R/'firin_v101.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,source,'-o',path],check=True)
def matrix(a,b):
    return [[sum(x*y for x,y in zip(row,col))&MASK for col in zip(*b)] for row in a]
def oracle(coeff,n,i,a,b):
    m=[[coeff[0],coeff[1],coeff[2]],[coeff[3],coeff[4],coeff[5]],[0,0,1]]
    v=[[a],[b],[1]];left=max(0,n-i)
    while left:
        if left&1:v=matrix(m,v)
        m=matrix(m,m);left>>=1
    return struct.pack('<3Q',v[0][0],v[1][0],max(n,i))
def source(coeff):
    # Sequential source writes; second expression uses old a via c.
    # For two written locals only, choose triangular sequential form
    # a'=p*a+q*b+r, b'=s*a'+t*b+u; compute composed matrix separately.
    p,q,r,s,t,u=coeff
    return ('let n=input64\nlet i=input64\nlet a=input64\nlet b=input64\n'
            f'while i<n\nset a=(a*{p})+(b*{q})+{r}\nset b=(a*{s})+(b*{t})+{u}\nset i=i+1\nend\nwrite64 a\nwrite64 b\nwrite64 i\nexit 0\n')
def composed(c):
    p,q,r,s,t,u=c
    return p,q,r,(p*s)&MASK,(q*s+t)&MASK,(r*s+u)&MASK
def main():
    rng=random.Random(101101);checks=compiled=runtime=closed=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def compile_one(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        coeffs=[(3,1,7,1,5,0),(0,0,1,0,0,2),(1,1,0,0,1,0),(1,0,7,1,1,0),(MASK,1,3,2,MASK,9),(2,4,6,8,10,12)]
        coeffs += [tuple(rng.getrandbits(64) for _ in range(6)) for _ in range(24)]
        for c in coeffs:
            text=source(c);ref,_=compile_one(text,'ref',['--no-opt']);ex,log=compile_one(text,'new',['--recurrence-v101','--recurrence-v101-stats'])
            m=re.search(rb'V101_RECURRENCE loops=(\d+) runtime2=(\d+) closed=(\d+) bytes=(\d+)',log)
            assert m,log
            count,rt,cl,bs=map(int,m.groups());assert count==1 and bs<=2048,(c,log)
            runtime+=rt;closed+=cl
            cases=[(n,i) for n in (0,1,2,7,8,9,17,63,127,1024,1<<20,MASK-1,MASK) for i in (0,1,n)]
            cases += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(12)]
            for n,i in cases:
                a,b=rng.getrandbits(64),rng.getrandbits(64);data=struct.pack('<4Q',n,i,a,b);expected=oracle(composed(c),n,i,a,b)
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(c,n,i,q,expected,log)
                if max(0,n-i)<=1024:
                    q=subprocess.run([ref],input=data,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
                checks+=1
            q=subprocess.run([ex],input=b'x'*31,capture_output=True,timeout=5);assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'');checks+=1
        for name in ('cfg_loop','cfg_backedge','coupled_compact','fib_compact','dual_same','ssa_dag_128'):
            text=fixture(name);ref,_=compile_one(text,'ref',['--no-opt']);ex,log=compile_one(text,'new',['--recurrence-v101','--recurrence-v101-stats'])
            m=re.search(rb'V101_RECURRENCE loops=(\d+) runtime2=(\d+) closed=(\d+) bytes=(\d+)',log);assert m
            count,rt,cl,bs=map(int,m.groups())
            if name=='cfg_loop':assert count==8 and cl==8,(name,log)
            if name=='cfg_backedge':assert count==0,(name,log)
            if name=='coupled_compact':assert rt==1,(name,log)
            a0,_=compile_one(text,'old_default',[],old);a1,_=compile_one(text,'new_default',[])
            assert a0.read_bytes()==a1.read_bytes(),name
            from fixtures import words_for
            for n in (0,1,7,8,9,127,1024):
                v=words_for(name,n,rng);data=struct.pack('<'+'Q'*len(v),*v)
                q=subprocess.run([ref],input=data,capture_output=True,timeout=5);z=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(z.returncode,z.stdout,z.stderr),(name,v,q,z,log)
                checks+=1
        assert runtime and closed
        print('V101_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'runtime2',runtime,'closed',closed,flush=True)
if __name__=='__main__':main()

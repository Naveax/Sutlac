"""V102 phase stabilization independent oracle, adversarial fallback and default identity."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v100'))
from fixtures import fixture
MASK=(1<<64)-1
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def build(path,old=False):
    source=R.parent/'firin-native-v101'/'firin_v101.c' if old else R/'firin_v102.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,source,'-o',path],check=True)
def condition(op,a,b):return a==b if op=='==' else a!=b if op=='!=' else a<b
def source(op,rev,key,stable,mult,bias):
    cond=f'{key}{op}b' if rev else f'b{op}{key}'
    return ('let n=input64\nlet i=input64\nlet b=input64\nlet a=input64\nlet t=input64\n'
            f'while i<n\nif {cond}\nset t=t+a+b\nelse\nset t=t*{mult}+a*{bias}+b\nend\nset b={stable}\nset i=i+1\nend\nwrite64 t\nwrite64 b\nwrite64 i\nexit 0\n')
def affine(n,x,a,b):
    while n:
        if n&1:x=(a*x+b)&MASK
        b=(a*b+b)&MASK;a=a*a&MASK;n>>=1
    return x
def oracle(c,v):
    op,rev,key,stable,mult,bias=c;n,i,b,a,t=v;left=max(0,n-i)
    if left:
        yes=condition(op,key,b) if rev else condition(op,b,key)
        t=(t+a+b if yes else t*mult+a*bias+b)&MASK
        yes=condition(op,key,stable) if rev else condition(op,stable,key)
        t=affine(left-1,t,1 if yes else mult,(a+stable if yes else a*bias+stable)&MASK)
        b=stable;i=n
    return struct.pack('<3Q',t,b,i)
def main():
    rng=random.Random(102102);checks=compiled=accepted=rejected=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def compile_one(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def phases(log):
            m=re.search(rb'V102_PHASE_REPORT loops=(\d+) bytes=(\d+)',log);assert m,log
            n,b=map(int,m.groups());assert b<=8192;return n
        for op in ('==','!=','<'):
            for rev in (False,True):
                for key,stable,mult,bias in ((3,4,19,0),(4,4,1,1),(7,2,0,3),(MASK,0,MASK,7),(1<<63,MASK,2,MASK)):
                    c=(op,rev,key,stable,mult,bias);text=source(*c)
                    ref,_=compile_one(text,'ref',['--no-opt']);ex,log=compile_one(text,'new',['--phase-v102','--phase-v102-stats'])
                    # V96 can prove one arm dead only if the input flag is
                    # already constant; here it is a runtime input.
                    assert phases(log)==1,(c,log);accepted+=1
                    ns=[(n,i) for n in (0,1,2,7,8,9,127,1024,1<<20,MASK-1,MASK) for i in (0,1,n)]
                    ns.extend((rng.getrandbits(64),rng.getrandbits(64)) for _ in range(16))
                    for n,i in ns:
                        for b in (key,stable,rng.getrandbits(64)):
                            v=(n,i,b,rng.getrandbits(64),rng.getrandbits(64));data=struct.pack('<5Q',*v);expected=oracle(c,v)
                            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(c,v,q,expected)
                            if max(0,n-i)<=1024:
                                q=subprocess.run([ref],input=data,capture_output=True,timeout=5)
                                assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
                            checks+=1
        text=fixture('cfg_backedge');ref,_=compile_one(text,'ref',['--no-opt']);ex,log=compile_one(text,'new',['--phase-v102','--phase-v102-stats']);assert phases(log)==8,log
        for n in (0,1,2,7,127,1024,32749):
            data=struct.pack('<2Q',n,rng.getrandbits(64));a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
            assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        base=source('==',False,3,4,19,1)
        for text in (base.replace('set b=4','set b=b+1'),base.replace('set t=t*19+a*1+b','set t=t+i'),base.replace('set t=t*19+a*1+b','set t=t%b'),base.replace('set t=t*19+a*1+b','set t=t*19+a*1+b\nwrite64 t'),base.replace('set t=t+a+b','set a=a+t')):
            ref,_=compile_one(text,'ref',['--no-opt']);ex,log=compile_one(text,'new',['--phase-v102','--phase-v102-stats']);assert phases(log)==0,log;rejected+=1
            for n in (0,1,2,7,127):
                data=struct.pack('<5Q',n,0,rng.randrange(5),rng.getrandbits(64),rng.getrandbits(64))
                a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        for name in ('cfg_backedge','cfg_loop','fib_compact','coupled_compact','dual_same'):
            text=fixture(name);a,_=compile_one(text,'old',[],old);b,_=compile_one(text,'new',[]);assert a.read_bytes()==b.read_bytes(),name
        print('V102_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'accepted',accepted,'rejected',rejected,flush=True)
if __name__=='__main__':main()

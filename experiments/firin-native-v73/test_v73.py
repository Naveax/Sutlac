"""Runtime invariant remainder: full-width mathematical and native oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v72'))
import test_v72
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v73.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
BASE='let n=input64\nlet i=input64\nlet t=input64\nlet k=input64\nlet m=input64\n'
SUFFIX='write64 t\nwrite64 i\nwrite64 n\nwrite64 k\nwrite64 m\nexit 0\n'
def body(key='k',divisor='m'):
    return f'while i<n\nset t=((t^{key})+i)%{divisor}\nset i=i+1\nend\n'
def oracle(n,i,t,k,m):
    if i>=n:return 0,t,i
    if m==0:return 75,0,0
    if m==1:return 0,0,n
    for j in range(i,n):t=(((t^k)+j)&MASK)%m
    return 0,t,n
def main():
    rng=random.Random(73073);mathchecks=checks=changed=0
    for m in [*range(1,4097),*[1<<j for j in range(64)],*[rng.getrandbits(64) or 1 for _ in range(2048)],MASK,MASK-1]:
        for x in (0,1,m-1,m,(m+1)&MASK,MASK,MASK-1,*[rng.getrandbits(64) for _ in range(64)]):
            if m==1:r=0
            elif m&(m-1)==0:r=x&(m-1)
            else:
                q=(x*((1<<64)//m))>>64
                r=x-q*m
                assert 0<=r<=MASK and 0<=x//m-q<=1
                if r>=m:r-=m
            assert r==x%m
            mathchecks+=1
    test_v72.main()
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_modes(s,variants):
            src.write_text(s);out=[]
            for j,flags in enumerate(variants):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
                assert q.returncode==0,(q.stderr,s)
                out.append(ex)
            return out
        def check(bins,data,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected)
            checks+=1
        divisors=[*range(0,33),63,64,65,127,128,129,255,256,257,65537,1<<32,(1<<32)+1,(1<<63)-1,1<<63,(1<<63)+1,MASK-1,MASK,*[rng.getrandbits(64) for _ in range(64)]]
        for key,divisor in [('k','m'),('m','m'),('n','m'),('k','n'),('n','n')]:
            bins=compile_modes(BASE+body(key,divisor)+SUFFIX,[[],['--runtime-rem'],['--no-opt']])
            assert bins[0].read_bytes()!=bins[1].read_bytes()
            changed+=1
            for m in divisors:
                for i,n in [(0,0),(1,0),(0,1),(0,7),(3,17),(0,127),(0,513),(MASK-31,MASK),(MASK,MASK)]:
                    t,k=rng.getrandbits(64),rng.getrandbits(64);env={'k':k,'m':m,'n':n}
                    status,out,idx=oracle(n,i,t,env[key],env[divisor])
                    expected=b'' if status else struct.pack('<5Q',out,idx,n,k,m)
                    check(bins,struct.pack('<5Q',n,i,t,k,m),status,expected)
        bins=compile_modes(BASE+body()+SUFFIX,[['--runtime-rem']])
        for n,i in [(MASK,0),(1<<63,1),(MASK,MASK-1)]:
            t,k=rng.getrandbits(64),rng.getrandbits(64)
            check(bins,struct.pack('<5Q',n,i,t,k,1),0,struct.pack('<5Q',0,n,n,k,1))
        for s in (body('i','m'),body('k','i'),body('t','m'),body('k','t'),body().replace('set i=i+1','set m=m+1\nset i=i+1'),body().replace('set i=i+1','write64 t\nset i=i+1'),body().replace('set i=i+1','set i=i+2')):
            bins=compile_modes(BASE+s+SUFFIX,[[],['--runtime-rem']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),s
        for flag in ('--no-opt','--no-strength','--no-reg-direct','--no-licm'):
            bins=compile_modes(BASE+body()+SUFFIX,[[flag],[flag,'--runtime-rem']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),flag
        bins=compile_modes(BASE+'write64 t\n'+body()+SUFFIX,[[],['--runtime-rem'],['--no-opt']])
        check(bins,struct.pack('<5Q',1,0,19,7,0),75,struct.pack('<Q',19))
        check(bins,struct.pack('<5Q',0,0,19,7,0),0,struct.pack('<6Q',19,19,0,0,7,0))
    print('V73_RUNTIME_REPORT',mathchecks,'mathematical cases,',checks,'native scenarios,',changed,'accepted code shapes PASS')
if __name__=='__main__':main()

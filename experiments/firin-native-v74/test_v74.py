"""V74 independent bounded integer oracle and native range/fallback parity."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v73'))
import test_v73
import test_inherited
from test_v73 import BASE,SUFFIX,body,oracle,MASK
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v74.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def classify(n,t,k,m):
    if m<=1 or m&(m-1)==0:return 0
    bits=(n|t|k|m).bit_length()
    return next((w for w in (8,16,32) if bits<w),64)
def main():
    rng=random.Random(74074);mathchecks=checks=0;coverage={}
    for width in (8,16,32):
        scale=1<<width;half=scale//2-1
        for j in range(50000):
            m=rng.randint(2,half);n=rng.randint(1,half);i=rng.randrange(n)
            t=rng.randint(0,half);k=rng.randint(0,half)
            if j%7==0:n=half;i=n-1;t=half;k=0;m=half
            x=(t^k)+i;q=(x*(scale//m))>>width;r=x-q*m
            assert x<scale and q*m<=x and x//m-q in (0,1)
            if r>=m:r-=m
            assert r==x%m and 0<=r<m
            mathchecks+=1
    test_v73.main()
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_modes(source,variants):
            src.write_text(source);out=[]
            for j,flags in enumerate(variants):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                out.append(ex)
            return out
        def check(bins,n,i,t,k,m,key='k',divisor='m',prefix=b''):
            nonlocal checks
            env={'k':k,'m':m,'n':n};kk,mm=env[key],env[divisor]
            status,out,idx=oracle(n,i,t,kk,mm)
            data=struct.pack('<5Q',n,i,t,k,m)
            expected=prefix+(b'' if status else struct.pack('<5Q',out,idx,n,k,m))
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected,key,divisor)
            if i<n:
                width=classify(n,t,kk,mm);coverage[width]=coverage.get(width,0)+1
            checks+=1
        for key,divisor in [('k','m'),('m','m'),('n','m'),('k','n'),('n','n')]:
            bins=compile_modes(BASE+body(key,divisor)+SUFFIX,[[],['--runtime-rem'],['--range-rem'],['--no-opt']])
            assert len({x.read_bytes() for x in bins})==4
            for width in (8,16,32,64):
                half=(1<<(width-1))-1
                for _ in range(128):
                    n=rng.randint(1,half);i=max(0,n-rng.randint(1,127))
                    t,k,m=[rng.randint(0,half) for _ in range(3)]
                    check(bins,n,i,t,k,m,key,divisor)
                for n in (half-1,half,half+1):
                    for v in (half-1,half,half+1,MASK):
                        for m in (0,1,2,3,7,half,half+1,MASK):
                            check(bins,n,n-7,v,v,m,key,divisor)
                for t,k,m in [(half,0,3),(0,half,3),(half,0,half),(half+1,0,7)]:
                    check(bins,half,half-127,t,k,m,key,divisor)
            check(bins,0,0,MASK,MASK,0,key,divisor)
            check(bins,MASK,MASK,MASK,MASK,0,key,divisor)
        for flag in ('--no-opt','--no-strength','--no-reg-direct','--no-licm'):
            bins=compile_modes(BASE+body()+SUFFIX,[[flag],[flag,'--range-rem']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),flag
        for s in (body('i','m'),body('k','i'),body('t','m'),body('k','t'),body().replace('set i=i+1','set i=i+2')):
            bins=compile_modes(BASE+s+SUFFIX,[[],['--range-rem']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),s
        bins=compile_modes(BASE+'write64 t\n'+body()+SUFFIX,[[],['--runtime-rem'],['--range-rem'],['--no-opt']])
        check(bins,1,0,19,7,0,prefix=struct.pack('<Q',19))
        check(bins,0,0,19,7,0,prefix=struct.pack('<Q',19))
        assert all(coverage.get(w,0)>0 for w in (0,8,16,32,64)),coverage
    print('V74_RANGE_REPORT',mathchecks,'math cases,',checks,'native cases, domain coverage',coverage,'PASS')
if __name__=='__main__':main()

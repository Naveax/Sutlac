"""Exact reciprocal u64 remainder: independent integer oracle and native parity."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v71'))
import test_v71
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v72.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def plan(m):
    # Independent arbitrary-precision formulation, not C quotient doubling.
    if m<3 or m>0x7fffffff or m&(m-1)==0:return None
    for k in range(31):
        scale=1<<(64+k);q=(scale+m-1)//m
        if q<=MASK and q*m-scale<=1<<k:return q,k
    return None
def loop(m):
    return f'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=((t^a)+i)%{m}\nset i=i+1\nend\nwrite64 t\nexit 0\n'
def oracle(n,a,m):
    t=7
    for i in range(n):t=(((t^a)+i)&MASK)%m
    return t
def main():
    rng=random.Random(72072);mathchecks=checks=changed=0
    divisors=list(range(1,4096))+[rng.randrange(1,1<<31) for _ in range(1024)]
    for m in divisors:
        p=plan(m)
        if p is None:continue
        q,k=p
        for x in (0,1,m-1,m,m+1,MASK,MASK-1,MASK-MASK%m,*[rng.getrandbits(64) for _ in range(128)]):
            got=(x*q)>>(64+k);assert got==x//m and x-got*m==x%m
            mathchecks+=1
    test_v71.main()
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
        def check(bins,data,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected)
            checks+=1
        ds=sorted(set(range(1,65))|{127,128,129,255,257,1023,1024,1025,65535,65537,0x7fffffff,0x80000000,1<<63,MASK}|{rng.randrange(2,1<<31) for _ in range(32)})
        for m in ds:
            for depth in (0,1,2,4,5,8,12):
                expr=f'(x%{m})'
                for _ in range(depth):expr='y+('+expr+')'
                source='let x=input64\nlet y=input64\nwrite64 '+expr+'\nwrite64 x\nwrite64 y\nexit 0\n'
                bins=compile_modes(source,[[],['--magic-rem'],['--no-opt']])
                diff=bins[0].read_bytes()!=bins[1].read_bytes()
                assert diff==(plan(m) is not None),(m,depth,diff,plan(m))
                changed+=diff
                for x in (0,1,m-1,m,min(m+1,MASK),MASK,MASK-1,rng.getrandbits(64)):
                    y=rng.getrandbits(64)
                    check(bins,struct.pack('<QQ',x,y),0,struct.pack('<3Q',(x%m+y*depth)&MASK,x,y))
        for m in (3,5,6,7,9,10,11,13,31,63,257,65537):
            bins=compile_modes(loop(m),[[],['--magic-rem'],['--no-opt']])
            for n in (0,1,7,127,20000):
                a=rng.getrandbits(64);check(bins,struct.pack('<QQ',n,a),0,struct.pack('<Q',oracle(n,a,m)))
        for flags in (['--no-opt'],['--no-strength']):
            bins=compile_modes('write64 input64%3\nexit 0\n',[flags,flags+['--magic-rem']])
            assert bins[0].read_bytes()==bins[1].read_bytes()
            check(bins,struct.pack('<Q',MASK),0,struct.pack('<Q',MASK%3))
        bins=compile_modes('let x=input64\nwrite64 x\nwrite64 x%0\nexit 0\n',[[],['--magic-rem'],['--no-opt']])
        check(bins,struct.pack('<Q',19),75,struct.pack('<Q',19))
        assert changed>0
    print('V72_MAGIC_REPORT',mathchecks,'mathematical cases,',checks,'native cases,',changed,'changed code shapes PASS')
if __name__=='__main__':main()

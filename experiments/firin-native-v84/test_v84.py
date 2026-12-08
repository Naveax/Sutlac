"""V84 complete polynomial block, exact wrapping and effects tests."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v83'))
import test_v83
import test_inherited
MASK=(1<<64)-1
BASE='let n=input64\nlet a=input64\nlet b=input64\nlet t=0\n'
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v84.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(kind,count):
    if kind=='mutation':return test_v83.fixture(kind,count)
    body={'linear':'set t=t+n*7+a-b\nset n=n+1\n',
          'quadratic':'set t=t+n*n+a*b\nset n=n+1\n',
          'cancel':'set t=t+n*a-a*n+7\nset n=n+1\n',
          'wrap':'set t=t+n*18446744073709551615+a*3\nset n=n+1\n',
          'affine':'set t=t*3+n+a\nset n=n+1\n'}[kind]
    return BASE+body*count+'write64 t\nexit 0\n'
def oracle(kind,count,n,a,b):
    t=0
    for _ in range(count):
        if kind=='mutation':t+=n*a+n*b
        elif kind=='linear':t+=n*7+a-b
        elif kind=='quadratic':t+=n*n+a*b
        elif kind=='cancel':t+=n*a-a*n+7
        elif kind=='wrap':t+=n*MASK+a*3
        else:t=t*3+n+a
        t&=MASK;n=(n+1)&MASK
    return t
def main():
    test_v83.main()
    rng=random.Random(84084);checks=math=changed=0
    for _ in range(20000):
        n,a,b,t=[rng.getrandbits(64) for _ in range(4)];k=rng.randrange(257)
        assert (t+oracle('mutation',k,n,a,b))&MASK==(t+(a+b)*(k*n+k*(k-1)//2))&MASK
        math+=1
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_one(source,name,flags):
            src.write_text(source);ex=p/name;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
            assert q.returncode==0,(q.stderr,source)
            return ex,q.stderr
        def check(bins,data,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected)
            checks+=1
        for kind in ('mutation','linear','quadratic','cancel','wrap','affine'):
            for count in (8,32,128):
                source=fixture(kind,count)
                base,_=compile_one(source,'base',[])
                no,_=compile_one(source,'no',['--no-opt'])
                poly,raw=compile_one(source,'poly',['--poly-block','--poly-stats'])
                m=re.fullmatch(rb'POLY_BLOCK ops=(\d+) terms=(\d+) cost=(\d+) factored=([01])\n',raw)
                assert m,(kind,count,raw)
                assert int(m[1])>int(m[3])+2
                if kind=='mutation':assert m[4]==b'1'
                assert base.read_bytes()!=poly.read_bytes();changed+=1
                for n,a,b in [(0,0,0),(MASK,MASK,MASK),(1<<63,MASK,1),*[tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(64)]]:
                    check([base,no,poly],struct.pack('<3Q',n,a,b),0,struct.pack('<Q',oracle(kind,count,n,a,b)))
        for expr in ('t*n*a*b','(t+n)^a','(n%7)*0','input64*0+n'):
            source=BASE+('set t='+expr+'\n')*32+'write64 t\nexit 0\n'
            base,_=compile_one(source,'base',[]);poly,raw=compile_one(source,'poly',['--poly-block','--poly-stats'])
            assert not raw and base.read_bytes()==poly.read_bytes(),expr
        for source in (fixture('mutation',32).replace('write64 t','write64 n\nwrite64 t'),fixture('mutation',32).replace('set n=n+1','set n=n+1\nwrite64 t',1)):
            base,_=compile_one(source,'base',[]);poly,raw=compile_one(source,'poly',['--poly-block','--poly-stats'])
            assert not raw and base.read_bytes()==poly.read_bytes()
        for flag in ('--no-opt','--no-strength','--no-reg-direct','--no-cse'):
            base,_=compile_one(fixture('mutation',32),'base',[flag]);poly,raw=compile_one(fixture('mutation',32),'poly',[flag,'--poly-block','--poly-stats'])
            assert not raw and base.read_bytes()==poly.read_bytes(),flag
        poly,_=compile_one(fixture('mutation',128),'poly',['--poly-block'])
        check([poly],struct.pack('<2Q',1,2),74,b'')
        assert changed==18
    print('V84_POLY_REPORT',math,'math cases,',checks,'native cases,',changed,'changed blocks PASS')
if __name__=='__main__':main()

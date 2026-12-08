"""V81 full-width affine recurrence oracle, counter and effect preservation."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v79'))
import test_v79
import test_inherited
MASK=(1<<64)-1
BASE='let n=input64\nlet i=input64\nlet t=input64\nlet a=input64\n'
SUFFIX='write64 t\nwrite64 i\nwrite64 n\nwrite64 a\nexit 0\n'
CASES=(('sum','t*7+t*3',10,0),('cancel','t*4-t*4',0,0),
 ('bias','(t*7+t*3+5)*3-17',30,MASK-1),
 ('multi','(t*7+a*3)-(a*3+t*2)',5,0),
 ('odd','t*9-t*2+17',7,17),('identity','t*7-t*6',1,0),
 ('add','t*7-t*6+9',1,9),('constant','t*7-t*7+13',0,13),
 ('high','t*9223372036854775808+t*9223372036854775808+5',0,5),
 ('negative','t*3-t*4-1',MASK,MASK))
def fixture(expr):return BASE+'while i<n\nset t='+expr+'\nset i=i+1\nend\n'+SUFFIX
def power(n,t,a,b):
    while n:
        if n&1:t=(t*a+b)&MASK
        b=(b*a+b)&MASK;a=a*a&MASK;n>>=1
    return t
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v81.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def main():
    test_v79.main()
    rng=random.Random(81081);checks=math=0
    for _ in range(20000):
        a,b,t=[rng.getrandbits(64) for _ in range(3)]
        k=rng.randrange(257);v=t
        for j in range(k):v=(a*v+b)&MASK
        assert v==power(k,t,a,b)
        k=rng.getrandbits(64);l=rng.randrange(MASK-k+1)
        assert power(k+l,t,a,b)==power(l,power(k,t,a,b),a,b)
        math+=2
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_modes(source,modes):
            src.write_text(source);out=[]
            for j,flags in enumerate(modes):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
                assert q.returncode==0,(q.stderr,source);out.append(ex)
            return out
        def check(bins,data,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected)
            checks+=1
        for name,expr,a,b in CASES:
            bins=compile_modes(fixture(expr),[[],['--affine-power'],['--no-opt'],['--auto-math','--affine-power']])
            assert bins[0].read_bytes()!=bins[1].read_bytes(),name
            pairs=[(0,0),(0,1),(1,0),(1,1),(2,1),(63,0),(64,0),(65,0),(127,3),(MASK,MASK-127),(MASK,MASK)]
            pairs += [(rng.randrange(257),rng.randrange(257)) for _ in range(32)]
            for n,i in pairs:
                t,k=rng.getrandbits(64),rng.getrandbits(64)
                expected=struct.pack('<4Q',power(max(0,n-i),t,a,b),max(i,n),n,k)
                check(bins,struct.pack('<4Q',n,i,t,k),0,expected)
            for n,i in [(MASK,0),(1<<63,1),(MASK,1<<63),(1<<40,17),(MASK,MASK-1)]:
                t,k=rng.getrandbits(64),rng.getrandbits(64)
                expected=struct.pack('<4Q',power(n-i,t,a,b),n,n,k)
                check([bins[1],bins[3]],struct.pack('<4Q',n,i,t,k),0,expected)
            for flag in ('--no-opt','--no-strength','--no-reg-direct','--no-licm'):
                x=compile_modes(fixture(expr),[[flag],[flag,'--affine-power']])
                assert x[0].read_bytes()==x[1].read_bytes(),(name,flag)
        for expr in ('t*a','t+i','t+n','t*t','t^a','(t%7)*0','input64*0+t'):
            bins=compile_modes(fixture(expr),[[],['--affine-power']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),expr
        for source in (fixture('t*7+t*3').replace('set i=i+1','set a=a+1\nset i=i+1'),fixture('t*7+t*3').replace('set i=i+1','write64 t\nset i=i+1'),fixture('t*7+t*3').replace('set i=i+1','set i=i+2')):
            bins=compile_modes(source,[[],['--affine-power']])
            assert bins[0].read_bytes()==bins[1].read_bytes()
        bins=compile_modes(BASE+'write64 t\nwhile i<n\nset t=(t%0)*0\nset i=i+1\nend\n'+SUFFIX,[[],['--affine-power'],['--no-opt']])
        check(bins,struct.pack('<4Q',1,0,19,7),75,struct.pack('<Q',19))
        check(bins,struct.pack('<4Q',0,0,19,7),0,struct.pack('<5Q',19,19,0,0,7))
    print('V81_POWER_REPORT',math,'math cases,',checks,'native cases PASS')
if __name__=='__main__':main()

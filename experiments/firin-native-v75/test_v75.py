"""V75 affine expression fusion, independent direct-evaluation oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v74'))
import test_v74
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v75.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
CASES=(
    ('x*7+x*3',lambda x,y:x*10),
    ('x*5-x*3',lambda x,y:x*2),
    ('x*9+x',lambda x,y:x*10),
    ('(x*8)*4',lambda x,y:x*32),
    ('x*4-x*4',lambda x,y:0),
    ('(x*7+x*3+5)*3-17',lambda x,y:x*30-2),
    ('(x*18446744073709551615+x)*7+9',lambda x,y:9),
    ('(x*9223372036854775808)*2',lambda x,y:0),
    ('(x*7+y*3)-(y*3+x*2)',lambda x,y:x*5),
    ('(x*13+9)*(5+7)-(x*3+4)*4',lambda x,y:(x*13+9)*12-(x*3+4)*4),
    ('(x*18446744073709551615+9)*7+x*8',lambda x,y:x+63),
    ('(x*1234567890123456789+x*9876543210987654321)+7',lambda x,y:x*11111111101111111110+7),
)
def tree(rng,depth):
    if depth==0 or rng.randrange(4)==0:
        if rng.randrange(2):return 'x',lambda x:x
        v=rng.choice([0,1,3,7,10,MASK,rng.getrandbits(64)])
        return str(v),lambda x:v
    a,fa=tree(rng,depth-1);op=rng.choice('+-*')
    if op=='*':
        v=rng.choice([0,1,3,7,10,MASK,rng.getrandbits(64)])
        b,fb=str(v),lambda x:v
    else:b,fb=tree(rng,depth-1)
    return '('+a+op+b+')',lambda x:((fa(x)+fb(x) if op=='+' else fa(x)-fb(x) if op=='-' else fa(x)*fb(x))&MASK)
def main():
    test_v74.main()
    rng=random.Random(75075);checks=changed=0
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
        flags=[[],['--affine-fusion'],['--no-opt']]
        base='let x=input64\nlet y=input64\n'
        for expr,calc in CASES:
            bins=compile_modes(base+'write64 '+expr+'\nwrite64 x\nwrite64 y\nexit 0\n',flags)
            assert bins[0].read_bytes()!=bins[1].read_bytes(),expr
            changed+=1
            for x in (0,1,2,MASK,1<<63,*[rng.getrandbits(64) for _ in range(32)]):
                y=rng.getrandbits(64)
                check(bins,struct.pack('<2Q',x,y),0,struct.pack('<3Q',calc(x,y)&MASK,x,y))
            bins=compile_modes(base+'set x='+expr+'\nwrite64 x\nwrite64 y\nexit 0\n',flags)
            for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(8)]):
                y=rng.getrandbits(64)
                check(bins,struct.pack('<2Q',x,y),0,struct.pack('<2Q',calc(x,y)&MASK,y))
        for j in range(256):
            expr,calc=tree(rng,3+j%4)
            bins=compile_modes(base+'write64 '+expr+'\nwrite64 x\nwrite64 y\nexit 0\n',flags)
            changed+=bins[0].read_bytes()!=bins[1].read_bytes()
            for x in (0,1,MASK,1<<63,*[rng.getrandbits(64) for _ in range(8)]):
                y=rng.getrandbits(64)
                check(bins,struct.pack('<2Q',x,y),0,struct.pack('<3Q',calc(x),x,y))
        for expr in ('x*y+x*3','(x%7)*0+x','x^x+x*3','x*3+y*5','input64*0+x*3'):
            source=base+'write64 '+expr+'\nexit 0\n'
            bins=compile_modes(source,[[],['--affine-fusion']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),expr
        for flag in ('--no-opt','--no-strength','--no-reg-direct'):
            bins=compile_modes(base+'write64 x*7+x*3\nexit 0\n',[[flag],[flag,'--affine-fusion']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),flag
        bins=compile_modes(base+'write64 x\nwrite64 (y%0)*0\nexit 0\n',flags)
        check(bins,struct.pack('<2Q',19,7),75,struct.pack('<Q',19))
        bins=compile_modes(base+'write64 x\nwrite64 input64*0+x*3\nexit 0\n',flags)
        check(bins,struct.pack('<2Q',19,7),74,struct.pack('<Q',19))
        # Verify loop entry/exit and branch target semantics.
        source='let n=input64\nlet i=0\nlet t=input64\nwhile i<n\nset t=t*7+t*3+5\nset i=i+1\nend\nwrite64 t\nwrite64 i\nexit 0\n'
        bins=compile_modes(source,flags)
        assert bins[0].read_bytes()!=bins[1].read_bytes()
        for n in (0,1,2,31,127,20000):
            t=rng.getrandbits(64);v=t
            for _ in range(n):v=(v*10+5)&MASK
            check(bins,struct.pack('<2Q',n,t),0,struct.pack('<2Q',v,n))
        assert changed>=12
    print('V75_FUSION_REPORT',checks,'native cases,',changed,'changed expression code shapes PASS')
if __name__=='__main__':main()

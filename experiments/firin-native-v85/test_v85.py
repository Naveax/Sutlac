"""V85 exact affine state jump, direct interpreter and independent matrix oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v84'))
import test_v84
import test_inherited
MASK=(1<<64)-1
BASE='let n=input64\nlet i=input64\nlet a=input64\nlet b=input64\nlet c=input64\n'
CASES={
 'triangle':('set a=a+b\nset b=b+1\n',2,lambda i,a,b,c:(a+b,b+1,c)),
 'shear':('set a=a+b\nset b=b+0\n',1,lambda i,a,b,c:(a+b,b,c)),
 'counter':('set a=a+i\n',2,lambda i,a,b,c:(a+i,b,c)),
 'fib':('set c=a\nset a=a+b\nset b=c\n',0,lambda i,a,b,c:(a+b,a,a)),
 'coupled':('set a=a*3+b+7\nset b=b*5+a\n',0,lambda i,a,b,c:(a*3+b+7,b*5+a*3+b+7,c)),
 'even':('set a=a*2+b*2+7\nset b=b*2+9\n',0,lambda i,a,b,c:(a*2+b*2+7,b*2+9,c)),
 'identity':('set a=a+b-b\nset b=b+a-a\n',1,lambda i,a,b,c:(a,b,c)),
 'negative':('set a=a-b\nset b=b-a\n',0,lambda i,a,b,c:(a-b,b-(a-b),c)),
}
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v85.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(kind,full=True):
    body=CASES[kind][0]
    return BASE+'while i<n\n'+body+'set i=i+1\nend\n'+('write64 a\nwrite64 b\nwrite64 c\nwrite64 i\nwrite64 n\nexit 0\n' if full else 'write64 a\nexit 0\n')
def step(kind,x):
    i,a,b,c,one=x
    y=CASES[kind][2](i,a,b,c)
    return [(i+1)&MASK,*[z&MASK for z in y],1]
def mat(kind):
    zero=step(kind,[0,0,0,0,1])
    cols=[]
    for k in range(4):
        x=[0,0,0,0,1];x[k]=1
        cols.append([(a-b)&MASK for a,b in zip(step(kind,x),zero)])
    cols.append(zero)
    return [list(row) for row in zip(*cols)]
def apply(a,x):return [sum(v*w for v,w in zip(row,x))&MASK for row in a]
def mul(a,b):return [[sum(a[i][k]*b[k][j] for k in range(len(a)))&MASK for j in range(len(a))] for i in range(len(a))]
def oracle(kind,n,i,a,b,c):
    x=[i,a,b,c,1];power=mat(kind);count=max(0,n-i)
    while count:
        if count&1:x=apply(power,x)
        power=mul(power,power);count>>=1
    return x[1],x[2],x[3],x[0],n
def parse(raw):
    m=re.fullmatch(rb'MATRIX_JUMP states=(\d+) degree=([012]) powers=(\d+)\n',raw)
    assert m,raw
    k,d,p=map(int,m.groups());assert 2<=k<=4 and (p==0 if d else 1<=p<=64)
    return k,d,p
def main():
    test_v84.main()
    rng=random.Random(85085);checks=math=0
    for _ in range(5000):
        kind=rng.choice(list(CASES));i,a,b,c=[rng.getrandbits(64) for _ in range(4)]
        k=rng.randrange(65);i=min(i,MASK-k)
        x=[i,a,b,c,1]
        for j in range(k):x=step(kind,x)
        assert oracle(kind,i+k,i,a,b,c)==(x[1],x[2],x[3],x[0],i+k);math+=1
        k=rng.randrange(MASK+1);l=rng.randrange(MASK-k+1)
        first=oracle(kind,k,0,a,b,c)
        assert oracle(kind,k+l,0,a,b,c)==oracle(kind,k+l,k,*first[:3]);math+=1
        if kind in ('triangle','shear','counter'):
            n=rng.getrandbits(64)
            expected=(a+n*b+n*(n-1)//2 if kind=='triangle' else a+n*b if kind=='shear' else a+n*(n-1)//2)&MASK
            assert oracle(kind,n,0,a,b,c)[0]==expected;math+=1
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_one(source,name,flags):
            src.write_text(source);ex=p/name;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
            assert q.returncode==0,(q.stderr,source)
            return ex,q.stderr
        def check(bins,v,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=struct.pack('<'+'Q'*len(v),*v),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(v,q,expected)
            checks+=1
        for kind,(_,degree,_) in CASES.items():
            source=fixture(kind);base,_=compile_one(source,'base',[])
            no,_=compile_one(source,'no',['--no-opt'])
            jump,raw=compile_one(source,'jump',['--matrix-jump','--matrix-stats'])
            assert parse(raw)[1]==degree,(kind,raw)
            assert base.read_bytes()!=jump.read_bytes()
            for n,i in [(0,0),(0,1),(1,0),(7,0),(64,0),(127,9),(MASK,MASK-7),(MASK,MASK),*[(rng.randrange(257),rng.randrange(257)) for _ in range(48)]]:
                a,b,c=[rng.getrandbits(64) for _ in range(3)]
                check([base,no,jump],[n,i,a,b,c],0,struct.pack('<5Q',*oracle(kind,n,i,a,b,c)))
            for n,i in [(MASK,0),(1<<63,1),(MASK,1<<63),(1<<40,17)]:
                a,b,c=[rng.getrandbits(64) for _ in range(3)]
                check([jump],[n,i,a,b,c],0,struct.pack('<5Q',*oracle(kind,n,i,a,b,c)))
            for flag in ('--no-opt','--no-strength','--no-reg-direct','--no-licm'):
                x,_=compile_one(source,'x',[flag]);y,raw=compile_one(source,'y',[flag,'--matrix-jump','--matrix-stats'])
                assert not raw and x.read_bytes()==y.read_bytes(),(kind,flag)
        for body in ('set a=a*b\nset b=b+1\n','set a=a^b\nset b=b+1\n','set a=a+c\nset b=b+1\n','set a=a%7\nset b=b+1\n','set a=input64\nset b=b+1\n','set n=n+1\nset b=b+1\n','set i=i+1\nset b=b+1\n','write64 a\nset b=b+1\n'):
            source=BASE+'while i<n\n'+body+'set i=i+1\nend\nwrite64 a\nexit 0\n'
            x,_=compile_one(source,'x',[]);y,raw=compile_one(source,'y',['--matrix-jump','--matrix-stats'])
            assert not raw and x.read_bytes()==y.read_bytes(),body
        jump,_=compile_one(fixture('fib'),'jump',['--matrix-jump'])
        check([jump],[1,0,7,9],74,b'')
    print('V85_MATRIX_REPORT',math,'math cases,',checks,'native cases PASS')
if __name__=='__main__':main()

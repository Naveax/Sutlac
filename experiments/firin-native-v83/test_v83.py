"""V83 exact V80 regressions and idempotent symbolic store preservation."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v82'))
import test_v82
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v83.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(kind,count):
    if kind=='memory':return test_v82.original_fixture(count)
    if kind=='mutation':
        return 'let n=input64\nlet a=input64\nlet b=input64\nlet t=0\n'+('set t=t+(n*a+n*b)\nset n=n+1\n'*count)+'write64 t\nexit 0\n'
    if kind=='simd':
        return f'array arr[{count}]\nlet n=input64\nlet x=input64\nlet y=input64\nlet i=0\nlet j=0\nlet t=7\nwhile j<{count}\nset arr[j]=j*x+y\nset j=j+1\nend\nwhile i<n\nset t=t+arr[i]\nset i=i+1\nend\nwrite64 t\nexit 0\n'
    source='let n=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdefg')+'let t=n\n'
    body='set t=((t+a)^b)*c-d+e\nset t=t^f\nset t=t+g\n' if kind=='seq' else 'set t=t^(((a*b)+(c*d))^((e*f)+(g*n)))\n'
    return source+body*count+'write64 t\nexit 0\n'
def oracle(kind,count,v):
    if kind=='memory':return test_v82.original_oracle(count,*v)
    if kind=='simd':
        n,x,y=v;return (7+x*n*(n-1)//2+n*y)&MASK
    if kind=='mutation':
        n,a,b=v;return ((a+b)*(count*n+count*(count-1)//2))&MASK
    n,a,b,c,d,e,f,g=v;t=n
    for _ in range(count):
        if kind=='seq':t=((((((t+a)&MASK)^b)*c-d+e)&MASK)^f)+g;t&=MASK
        else:t^=((a*b+c*d)&MASK)^((e*f+g*n)&MASK)
    return t
def words(kind,count,rng,j):
    if kind=='simd':return [rng.randrange(count+1),rng.getrandbits(64),rng.getrandbits(64)]
    if kind=='mutation':return [rng.getrandbits(64) for _ in range(3)]
    v=[rng.getrandbits(64) for _ in range(8)]
    if kind=='memory':v[1]%=16;v[2]=v[1] if j%2 else v[2]%16
    return v
def stable_stats(raw):
    m=re.fullmatch(rb'SSA_STABLE accepted=([01]) skipped=(\d+) selects=(\d+)\n',raw);assert m,raw
    return tuple(map(int,m.groups()))
def main():
    test_v82.main()
    rng=random.Random(83083);checks=math=skips=0
    for _ in range(10000):
        key=[rng.randrange(16),rng.randrange(16)];arr=[0]*16;v=[0,0];stamp=[0,0];cache=[None,None]
        for j in range(1,65):
            k=rng.randrange(2);o=1-k
            if rng.randrange(2):
                value=v[k] if rng.randrange(2) else rng.getrandbits(64)
                arr[key[k]]=value
                if stamp[k] and value==v[k] and stamp[k]>=stamp[o]:skips+=1
                else:v[k]=value;stamp[k]=j;cache=[None,None]
            else:
                if cache[k] is None:cache[k]=v[o] if stamp[o]>stamp[k] and key[k]==key[o] else v[k]
                assert cache[k]==arr[key[k]];math+=1
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_one(source,name,flags):
            src.write_text(source);ex=p/name;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
            assert q.returncode==0,(q.stderr,source);return ex,q.stderr
        def check(bins,data,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected)
            checks+=1
        for kind,count in [('seq',8),('seq',32),('seq',128),('mutation',32),('mutation',128),('dag',32),('dag',128),('simd',2048),('simd',4096)]:
            source=fixture(kind,count)
            base,_=compile_one(source,'base',[])
            auto,_=compile_one(source,'auto',['--auto-math'])
            safe,raw=compile_one(source,'safe',['--auto-safe','--auto-safe-stats','--auto-math-stats'])
            if kind in ('seq','mutation') and count==128:
                assert b'rejected=1' in raw and base.read_bytes()==safe.read_bytes(),raw
            if kind=='simd':assert b'array_control_flow=1' in raw and base.read_bytes()==safe.read_bytes(),raw
            if kind=='dag' and count==128:assert b'rejected=0' in raw and b'backend=ssa' in raw,raw
            for j in range(64):
                v=words(kind,count,rng,j);check([base,auto,safe],struct.pack('<'+'Q'*len(v),*v),0,struct.pack('<Q',oracle(kind,count,v)))
        for count in (1,8,32,128):
            source=fixture('memory',count)
            base,_=compile_one(source,'base',[])
            virtual,raw=compile_one(source,'virtual',['--ssa-virtual','--ssa-virtual-stats'])
            old=test_v82.parse(raw)
            stable,raw=compile_one(source,'stable',['--virtual-stable','--virtual-stable-stats'])
            accepted,skipped,selects=stable_stats(raw)
            assert accepted and selects<=old[6],(old,raw)
            if count==128:assert skipped>=100 and selects==1 and stable.stat().st_size<virtual.stat().st_size,(old,raw)
            for j in range(128):
                v=words('memory',count,rng,j);check([base,virtual,stable],struct.pack('<8Q',*v),0,struct.pack('<Q',oracle('memory',count,v)))
            check([base,virtual,stable],struct.pack('<8Q',19,16,0,1,2,3,4,5),76,b'')
            check([base,virtual,stable],struct.pack('<8Q',19,0,16,1,2,3,4,5),76,b'')
        # Intervening aliasing store MUST invalidate an apparently repeated value.
        source=test_v82.BASE+'set x[a]=c\nset x[b]=d\nset t=x[a]\nset x[a]=c\nwrite64 t\nset t=x[b]\nwrite64 t\nexit 0\n'
        base,_=compile_one(source,'base',[]);stable,_=compile_one(source,'stable',['--virtual-stable'])
        check([base,stable],struct.pack('<4Q',3,3,7,9),0,struct.pack('<2Q',9,7))
        check([base,stable],struct.pack('<4Q',3,4,7,9),0,struct.pack('<2Q',7,9))
        for flag in ('--no-opt','--no-reg-direct'):
            base,_=compile_one(fixture('seq',128),'base',[flag]);safe,_=compile_one(fixture('seq',128),'safe',[flag,'--auto-safe'])
            assert base.read_bytes()==safe.read_bytes(),flag
    print('V83_SAFE_REPORT',math,'symbolic comparisons,',skips,'idempotent skips,',checks,'native cases PASS')
if __name__=='__main__':main()

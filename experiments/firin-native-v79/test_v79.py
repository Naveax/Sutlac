"""Automatic host policy, bounded search, native parity and deterministic output."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v78'))
import test_v78
import test_v73
import test_v75
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v79.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def parse(raw):
    lines=raw.decode().splitlines()
    m=re.fullmatch(r'AUTO_MATH target=([123]) backend=(ssa|legacy|disabled|explicit) arithmetic=(\d+)',lines[0]);assert m,raw
    target,backend,arithmetic=m.groups();target=int(target)
    if backend=='ssa':
        assert len(lines)==2,raw
        p=re.fullmatch(r'AUTO_PLAN tried=(\d+) selected=(\d+) score=(\d+) baseline_slots=(\d+) slots=(\d+)',lines[1]);assert p,raw
        tried,selected,score,base,slots=map(int,p.groups())
        assert tried==3 and selected in (0,2,5) and slots<=base
    else:
        assert len(lines)==1,raw
        tried=0;selected=None
    return target,backend,tried,selected
def fixtures():
    yield from test_v78.fixtures()
    yield 'tiny','let a=input64\nlet b=input64\nlet t=a*b\nwrite64 t\nexit 0\n',False,2,lambda v:v[0]*v[1]&MASK
    yield 'mod_constant','let a=input64\nlet t=a%7\nwrite64 t\nexit 0\n',False,1,lambda v:v[0]%7
    yield 'runtime_mod',test_v73.BASE+test_v73.body()+'write64 t\nexit 0\n',False,5,lambda v:test_v73.oracle(*v)[1]
    yield 'affine_loop','let n=input64\nlet t=input64\nlet i=0\nwhile i<n\nset t=t*7+t*3+5\nset i=i+1\nend\nwrite64 t\nexit 0\n',False,2,lambda v:affine(v)
def affine(v):
    n,t=v
    for _ in range(n):t=(t*10+5)&MASK
    return t
def inputs(name,mem,argc,rng):
    v=[rng.getrandbits(64) for _ in range(argc)]
    if mem:v[0]%=16;v[1]=v[0] if rng.randrange(2) else v[1]%16
    if name=='runtime_mod':v[0]%=129;v[1]%=129;v[4]=rng.choice([1,2,3,7,10,MASK])
    if name=='affine_loop':v[0]%=129
    return v
def main():
    test_v78.main()
    rng=random.Random(79079);checks=0;backends=set();selected=set()
    vendor=next((x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('vendor_id')),'')
    host={'GenuineIntel':2,'AuthenticAMD':3}.get(vendor,1)
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        def compile_one(source,name,flags):
            src.write_text(source);ex=p/name;ex.unlink(missing_ok=True)
            q=subprocess.run([c,src,'-o',ex,*flags],capture_output=True);assert q.returncode==0,(q.stderr,source)
            return ex,q.stderr
        for name,source,mem,argc,oracle in fixtures():
            base,_=compile_one(source,'baseline',[])
            bins=[base]
            for j,target in enumerate(('host','generic','intel','amd')):
                flags=['--auto-math','--auto-math-stats']+([] if target=='host' else ['--auto-target='+target])
                ex,raw=compile_one(source,f'auto{j}',flags)
                t,backend,tried,k=parse(raw)
                assert t==(host if j==0 else j),(target,raw)
                backends.add(backend);selected.add(k)
                again,other=compile_one(source,'again',flags)
                assert raw==other and ex.read_bytes()==again.read_bytes()
                if name in ('tiny','mod_constant','runtime_mod','affine_loop'):assert backend=='legacy'
                bins.append(ex)
            for _ in range(20):
                v=inputs(name,mem,argc,rng);data=struct.pack('<'+'Q'*argc,*v);expected=struct.pack('<Q',oracle(v))
                for ex in bins:
                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(name,q,expected,v)
                checks+=1
            if mem:
                for ex in bins:
                    q=subprocess.run([ex],input=struct.pack('<4Q',16,0,7,9),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(76,b'',b'')
                checks+=1
        source=test_v73.BASE+test_v73.body()+'write64 t\nexit 0\n'
        for n,status in ((0,0),(1,75)):
            ex,_=compile_one(source,'trap',['--auto-math'])
            q=subprocess.run([ex],input=struct.pack('<5Q',n,0,19,7,0),capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(status,b'' if status else struct.pack('<Q',19),b'');checks+=1
        source=test_v78.test_v76.fixture('dag',32)
        for flag,backend in (('--no-opt','disabled'),('--no-reg-direct','disabled'),('--ssa-native','explicit')):
            ex,_=compile_one(source,'explicit',[flag]);auto,raw=compile_one(source,'override',[flag,'--auto-math','--auto-math-stats'])
            assert parse(raw)[1]==backend and ex.read_bytes()==auto.read_bytes()
        assert {'ssa','legacy'}<=backends and selected-{None,0},(backends,selected)
    print('V79_AUTO_REPORT',checks,'native cases, host target',host,'backends',sorted(backends),'PASS')
if __name__=='__main__':main()

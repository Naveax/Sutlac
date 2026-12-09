"""V78 deterministic cost selection and independent native output oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v77'))
import test_v77
import test_v76
import test_inherited
MASK=(1<<64)-1
TARGETS=('generic','intel','amd')
WEIGHTS=((3,4,4,3,2),(3,4,5,4,2),(3,4,4,3,3))
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v78.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def parse(raw,target):
    lines=raw.decode().splitlines();assert len(lines)==7,raw
    rows=[]
    for k,line in enumerate(lines[:6]):
        m=re.fullmatch(r'SSA_COST candidate=(\d+) work=(\d+) depth=(\d+) loads=(\d+) stores=(\d+) slots=(\d+) score=(\d+) eligible=([01])',line)
        assert m,line
        i,w,d,l,s,slots,score,eligible=map(int,m.groups())
        _,_,spill,depth,work=WEIGHTS[TARGETS.index(target)]
        assert i==k and score==w*work+d*depth+(l+s+slots)*spill
        rows.append((score,slots,eligible))
    for score,slots,eligible in rows:assert eligible==int(slots<=rows[0][1])
    m=re.fullmatch(r'SSA_COST selected=(\d+) target=(\d+) score=(\d+) baseline_slots=(\d+)',lines[-1]);assert m,raw
    k,t,s,b=map(int,m.groups())
    assert t==TARGETS.index(target)+1 and b==rows[0][1]
    assert (s,k)==min((score,i) for i,(score,_,ok) in enumerate(rows) if ok)
    return k
def fixtures():
    for kind in ('dag','reuse','mutation','memory'):
        for count in (8,32,128):
            yield kind+str(count),test_v76.fixture(kind,count),kind=='memory',4,lambda v,k=kind,n=count:test_v76.oracle(k,n,*v)
    for label,expr,calc in test_v77.CASES:
        for count in (8,32):
            yield label+str(count),test_v77.fixture(expr,count),False,3,lambda v,f=calc,n=count:test_v77.oracle(f,n,*v)
def main():
    test_v77.main()
    rng=random.Random(78078);checks=0;selected=set()
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for name,source,mem,argc,oracle in fixtures():
            src.write_text(source);bins=[]
            base=['--ssa-memory'] if mem else []
            for j,target in enumerate(TARGETS):
                ex=p/f'cost{j}';ex.unlink(missing_ok=True);opts=[*base,'--ssa-cost='+target,'--ssa-cost-stats']
                q=subprocess.run([c,src,'-o',ex,*opts],capture_output=True)
                assert q.returncode==0,(q.stderr,name)
                k=parse(q.stderr,target);selected.add(k)
                again=p/'again';again.unlink(missing_ok=True)
                qq=subprocess.run([c,src,'-o',again,*opts],capture_output=True)
                assert qq.returncode==0 and qq.stderr==q.stderr and again.read_bytes()==ex.read_bytes(),(name,target,qq.returncode,qq.stderr,q.stderr)
                explicit=p/'explicit';explicit.unlink(missing_ok=True)
                flags=[['--ssa-native'],['--ssa-reuse'],['--ssa-identity']][k//2]+(['--ssa-schedule'] if k%2 else [])
                # Identity/reuse explicit paths have their own spill rejection,
                # so compare behavior, not necessarily bytes.
                qq=subprocess.run([c,src,'-o',explicit,*base,*flags],capture_output=True)
                assert qq.returncode==0,qq.stderr
                bins.append((ex,explicit.read_bytes()))
            for i in range(24):
                v=[rng.getrandbits(64) for _ in range(argc)]
                if mem:v[0]%=16;v[1]=v[0] if i%2 else v[1]%16
                data=struct.pack('<'+'Q'*argc,*v);expected=struct.pack('<Q',oracle(v))
                for ex,raw in bins:
                    explicit=p/'explicit';explicit.write_bytes(raw)
                    for target in (ex,explicit):
                        q=subprocess.run([target],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(name,q,expected)
                checks+=1
            if mem:
                data=struct.pack('<4Q',16,0,7,9)
                for ex,_ in bins:
                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5);assert (q.returncode,q.stdout,q.stderr)==(76,b'',b'')
                checks+=1
        # No cost diagnostics when native backend cannot handle the operation.
        src.write_text('let a=input64\nlet t=a%7\nwrite64 t\nexit 0\n')
        for target in TARGETS:
            ex=p/'fallback';ex.unlink(missing_ok=True);q=subprocess.run([c,src,'-o',ex,'--ssa-cost='+target,'--ssa-cost-stats'],capture_output=True)
            assert q.returncode==0 and not q.stderr
            q=subprocess.run([ex],input=struct.pack('<Q',19),capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<Q',5),b'')
            checks+=1
        assert selected-{0},selected
    print('V78_COST_REPORT',checks,'native inputs, deterministic six-plan oracle PASS; selected',sorted(selected))
if __name__=='__main__':main()

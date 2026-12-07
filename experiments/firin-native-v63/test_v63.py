"""V63 independent interval reconstruction, overlap and spill checks."""
import json,os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v62'))
import test_v62
import test_v61
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v63.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def verify_allocation(data):
    records=[json.loads(x) for x in data.splitlines()]
    filtered=[x for x in records if x['kind'] not in ('allocation','allocation_summary')]
    test_v62.verify_liveness(b'\n'.join(json.dumps(x).encode() for x in filtered))
    graphs=test_v61.validate(b'\n'.join(json.dumps(x).encode() for x in filtered if x['kind'] not in ('live','pressure')))
    reports=[];current=None
    for x in records:
        if x['kind']=='body':current={'alloc':{},'live':[],'summary':None}
        elif x['kind']=='live':current['live'].append(x)
        elif x['kind']=='allocation':
            assert x['value'] not in current['alloc'];current['alloc'][x['value']]=x
        elif x['kind']=='allocation_summary':
            assert current['summary'] is None;current['summary']=x
        elif x['kind']=='end_body':reports.append(current)
    assert len(graphs)==len(reports)
    total=spills=0
    for g,r in zip(graphs,reports):
        values=g['values'];blocks=g['blocks'];alloc=r['alloc'];summary=r['summary']
        real={i:v for i,v in values.items() if v['type']<5}
        assert set(alloc)==set(real)
        points={i:[0 if not v['block'] else 2*v['at']+(1 if v['op']=='phi' else 2)] for i,v in real.items()}
        for v in values.values():
            for i in v['inputs']:
                if i in real:points[i].append(2*v['at']+2 if v['block'] else 0)
        for x in g['incoming']:
            if x['value'] in real:points[x['value']].append(2*blocks[x['from']]['last']+1 if x['from'] else 0)
        for x in r['live']:
            b=x['block'];points[x['value']].append(2*blocks[b]['last' if x['side']=='out' else 'first']+1 if b else 0)
        bank={i:[] for i in range(1,6)};slots=set()
        for i,x in alloc.items():
            assert (x['first'],x['last'])==(min(points[i]),max(points[i])),(i,x,points[i])
            reg,slot=x['register'],x['spill']
            assert bool(reg)!=bool(slot)
            if reg:
                assert reg in bank;bank[reg].append((x['first'],x['last'],i))
            else:
                assert slot not in slots and slot>0;slots.add(slot)
        for intervals in bank.values():
            intervals.sort()
            assert all(a[1]<b[0] for a,b in zip(intervals,intervals[1:])),intervals
        assert summary['values']==len(real) and summary['register_budget']==5
        assert 0<=summary['peak_active']<=5 and slots==set(range(1,summary['spills']+1))
        total+=len(real);spills+=len(slots)
    return total,spills
def main():
    test_v62.main()
    rng=random.Random(63063)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    total=spills=checks=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        cases=[('exit 0\n',b'',b''),
               ('fn f(a)\nlet t=0\nwhile t<a\nset t=t+1\nend\nreturn t\nend\nlet n=input64\nwrite64 f(n)\nexit 0\n',struct.pack('<Q',17),struct.pack('<Q',17))]
        for j in range(128):
            n=rng.randrange(0,24);a=rng.getrandbits(64);k=rng.randrange(1,9);v=0
            for i in range(1,n+1):
                if i==k:continue
                if i==k+3:break
                v=((v+a)^i)&MASK
            source='let n=input64\nlet a=input64\nlet k=input64\nlet i=0\nlet t=0\nwhile i<n\nset i=i+1\nif i==k\ncontinue\nend\nif i==k+3\nbreak\nend\nset t=(t+a)^i\nend\nwrite64 t\nexit 0\n'
            cases.append((source,struct.pack('<3Q',n,a,k),struct.pack('<Q',v)))
        names=list('abcdefghi')
        source=''.join('let '+x+'=input64\n' for x in names)+'write64 '+'+'.join(names)+'\nexit 0\n'
        cases.append((source,struct.pack('<9Q',*range(9)),struct.pack('<Q',36)))
        cases.append(('let a=input64\nlet t=0\n'+('if a<5\nset t=t+1\nelse\nset t=t+2\nend\n'*200)+'write64 t\nexit 0\n',struct.pack('<Q',1),struct.pack('<Q',200)))
        for source,data,expected in cases:
            src.write_text(source);a=p/'plain';b=p/'dump';d=p/'repeat'
            for ex in (a,b,d):ex.unlink(missing_ok=True)
            subprocess.run([c,src,'-o',a,*mode],check=True)
            q=subprocess.run([c,src,'-o',b,*mode,'--dump-allocation'],capture_output=True,check=True)
            v,s=verify_allocation(q.stderr);total+=v;spills+=s
            again=subprocess.run([c,src,'-o',d,*mode,'--dump-allocation'],capture_output=True,check=True)
            assert q.stderr==again.stderr and a.read_bytes()==b.read_bytes()==d.read_bytes()
            q=subprocess.run([b],input=data,capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
            checks+=1
    assert spills>0
    print('V63_ALLOC_REPORT',checks,'native parity cases,',total,'allocated values,',spills,'planned spills, interval and overlap checks PASS')
if __name__=='__main__':main()

"""Fail-closed diagnostic report verification for the R09 targeted gate."""
import hashlib, json, os, random, statistics, struct, sys
from test_affine_array import NAMES, R, V, E, RIVALS, sizes, words_for, pack, digest, stats

PIN = {
    "reference.c": "a28a3559837f770e312b4d3af1ef9c61e9be01af",
    "reference.rs": "408a677af541c1ecaf75b8b3b5bfcec22b79d371",
    "fixtures.py": "0e08283da79c942eaf6d52a76bfb2d496096916d",
    "final_bench.py": "33bae35e83fbe68337a4863ae630d19d5fa0aa78",
    "support.py": "6be26ecb2b9600899f751016ac96bc69b081402c",
    "goal.py": "515280cf3d8a1ddf1200278be7d72298e1a1127a",
    "launch.c": "ea03c7090c1b1de26d3cb4088c81c69f3e7df41d",
    "native_launch.py": "254945ec11a8a12bfa70fe67a1ebba17aa4da5fe"
}
CASES = ('constant_call','constant','super45','super81','dep0','dep1','dep2','dep4','dep8','lea7','lea11','lea13','lea17','lea19','lea21','lea37','lea41','lea73','chain3','chain6','chain12','dep6','dep10','dep12','dep16','dep24','dep256','dep65536','dep4294967296','dep9223372036854775808','dep18446744073709551614','odd0','odd1','odd2','odd3','odd4','odd5','hash0','hash1','hash2','hash3','hash4','hash5','hash6','hash7','hash8','parallel14','parallel22','parallel23','parallel26','parallel29','parallel33','parallel38','parallel39','parallel42','parallel43','parallel49','parallel74','parallel75','parallel77')
from fixtures import ODD,HASH
from test_affine_array import PROFILE
from test_xor_phase_v126 import OPT
LABELS = {'v117','v126',*RIVALS}
COUNTS = {'body_ns':101,'process_ns':31,'native_process_ns':101,'compile_ns':5}

def verify_sources():
    for name, expected in PIN.items():
        data = (V/name).read_bytes()
        blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        assert blob == expected, (name,blob,expected)

def shard_cases(shard):
    assert 0<=shard<3
    return CASES[shard::3]

def diagnostics(name):
    return [[20000,13],[32749,(1<<63)|13]] if name in ('super45','super81') else []

def route(name,v,sites):
    if not sites:return 'no-site'
    if v[0]<1024:return 'short'
    if name.startswith(('dep','lea','super','odd')):
        k=v[1]
        if k&~((1<<63)|15):return 'unsupported-key'
        if not k&15:return 'legacy-affine'
        return 'eligible-model'
    return 'unclassified'

def expected_rows(shard):
    rows = set()
    for name in shard_cases(shard):
        rng = random.Random(35035+NAMES.index(name))
        tr,ho,fin = sizes(name)
        for n in (*tr,*ho):
            words_for(name,n,rng)
        final = [words_for(name,n,rng) for n in fin]
        for v in final[-3:]:
            rows.add(('frozen',name,str(v[0]),pack(v).hex()))
        for v in diagnostics(name):rows.add(('diagnostic',name,str(v[0]),pack(v).hex()))
    return rows

def verify_metric(results,goal,metric):
    assert set(results)==LABELS
    med={}
    for label in LABELS:
        rec=results[label][metric]
        raw=rec['raw']
        assert len(raw)==COUNTS[metric]
        assert all(type(x)==int and x>0 for x in raw)
        assert rec==stats(raw), (label,metric,'summary mismatch')
        med[label]=statistics.median(raw)
    assert set(goal)==set(RIVALS)
    for k in RIVALS:
        want=5*med['v126']<=med[k]
        assert goal[k]['pass'] is want
        assert goal[k]['speedup']==med[k]/med['v126']
    return all(goal[k]['pass'] for k in RIVALS)

def checksum(name,data):
    v=struct.unpack('<'+'Q'*(len(data)//8),data)
    n=v[0];mask=(1<<64)-1
    assert n<=32749
    if name.startswith('chain'):
        t=v[1];values=v[2:]
        for _ in range(n):
            for j in range(int(name[5:])):
                a=values[j%6];op=j%6
                if op in (0,4):t=(t+a)&mask
                elif op in (1,5):t^=a
                elif op==2:t=(t*a)&mask
                else:t=(t-a)&mask
    elif name.startswith('hash'):
        assert v[1]==7
        m=int(HASH[int(name[4:])][0]);t=7
        for _ in range(n):t=((t^v[2])*m)&mask
    else:
        t=7
        if name=='constant':
            t=0;m=3;k=(13*19+17)*(13+19+11)
        elif name=='constant_call':
            t=0;m=3;k=((123*7+456)%997)*3+5
        elif name.startswith('odd'):
            m=int(ODD[int(name[3:])][0]);k=v[1]
        elif name.startswith('parallel'):
            m=int(name[8:]);k=v[1]
        elif name.startswith('super'):
            m=int(name[5:]);k=v[1]
        else:
            m=int(name[3:]);k=v[1]
        for i in range(n):t=((t^k)*m+i)&mask
    return struct.pack('<Q',t)

def verify_report(report):
    verify_sources()
    assert report['head']==os.environ['EXPECTED']
    assert report['bootstrap']==os.environ['CC']
    assert report['training_ns']==0
    assert report['source_sha256']==digest(E/'firin-native-v116'/'firin_v116.c')
    assert report['source_hashes']=={k:digest(V/k) for k in PIN}
    assert set(report['versions'])==set(RIVALS)
    assert report['profiles']=={'v117':PROFILE,'v126':[*PROFILE,OPT]}
    shard=int(os.environ.get('SHARD','0'))
    assert report['shard']==shard
    selected=shard_cases(shard);expected=expected_rows(shard)
    assert len(report['rows'])==len(expected) and len(report['builds'])==len(selected)
    assert {(r['dataset'],r['case'],r['n'],r['input']) for r in report['rows']}==expected
    assert {b['case'] for b in report['builds']}==set(selected)
    passes={m:0 for m in COUNTS}
    for r in report['rows']:
        assert bytes.fromhex(r['checksum'])==checksum(r['case'],bytes.fromhex(r['input']))
        assert set(r['fivefold'])==set(COUNTS)-{'compile_ns'}
        v=struct.unpack('<'+'Q'*(len(bytes.fromhex(r['input']))//8),bytes.fromhex(r['input']))
        assert r['sites'] in (0,1) and r['route_model']==route(r['case'],v,r['sites'])
        for m in r['fivefold']:
            passed=verify_metric(r['results'],r['fivefold'][m],m)
            if r['dataset']=='frozen':passes[m]+=passed
    for b in report['builds']:
        assert set(b['fivefold'])=={'compile_ns'}
        passes['compile_ns']+=verify_metric(b['results'],b['fivefold']['compile_ns'],'compile_ns')
    print('V126_REPORT_VERIFIED',json.dumps(passes,sort_keys=True),flush=True)

if __name__=='__main__':
    if '--sources-only' in sys.argv:
        verify_sources()
        print('V126_FROZEN_BLOBS 8/8 MATCH',flush=True)
    else:
        verify_report(json.loads((R/'v126_report.json').read_text()))

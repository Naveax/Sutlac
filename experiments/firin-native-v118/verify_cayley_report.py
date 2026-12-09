"""Fail-closed diagnostic report verification for the R08 targeted gate."""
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
CASES = ('fib_compact','coupled_compact','affine_sum','affine_cancel','affine_bias','affine_multi','register','repeated','invariant')
from test_affine_array import PROFILE
from test_cayley_v125 import OPT
LABELS = {'v117','v125',*RIVALS}
COUNTS = {'body_ns':101,'process_ns':31,'native_process_ns':101,'compile_ns':5}

def verify_sources():
    for name, expected in PIN.items():
        data = (V/name).read_bytes()
        blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        assert blob == expected, (name,blob,expected)

def expected_rows():
    rows = set()
    for name in CASES:
        rng = random.Random(35035+NAMES.index(name))
        tr,ho,fin = sizes(name)
        for n in (*tr,*ho):
            words_for(name,n,rng)
        final = [words_for(name,n,rng) for n in fin]
        for v in final[-3:]:
            rows.add((name,str(v[0]),pack(v).hex()))
    assert len(rows)==27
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
        want=5*med['v125']<=med[k]
        assert goal[k]['pass'] is want
        assert goal[k]['speedup']==med[k]/med['v125']
    return all(goal[k]['pass'] for k in RIVALS)

def checksum(name,data):
    n,a,*rest=struct.unpack('<'+'Q'*(len(data)//8),data)
    mask=(1<<64)-1
    assert n<=1048576
    if name=='fib_compact':
        b=rest[0]
        for _ in range(n):a,b=(a+b)&mask,a
        t=a
    elif name=='coupled_compact':
        b=rest[0]
        for _ in range(n):
            a=(a*3+b+7)&mask;b=(b*5+a)&mask
        t=a
    elif name in ('affine_sum','affine_cancel','affine_bias','affine_multi'):
        t=a
        for _ in range(n):
            if name=='affine_sum':t=(t*7+t*3)&mask
            elif name=='affine_cancel':t=(t*4-t*4)&mask
            elif name=='affine_bias':t=((t*7+t*3+5)*3-17)&mask
            else:t=((t*7+a*3)-(a*3+t*2))&mask
    elif name=='register':
        b=rest[0];t=0
        for _ in range(n):
            t=((t+a)&mask)^b;a=(a+b)&mask;b=(a-b)&mask
    elif name=='repeated':
        b=rest[0];t=0
        for _ in range(n):
            x=(a*b)&mask;t=(x+(x^t))&mask;a=(a+1)&mask
    elif name=='invariant':
        b=rest[0];t=0;x=(a*b)&mask
        for i in range(n):t=((t^x)*3+i)&mask
    else:raise AssertionError(name)
    return struct.pack('<Q',t)

def verify_report(report):
    verify_sources()
    assert report['head']==os.environ['EXPECTED']
    assert report['bootstrap']==os.environ['CC']
    assert report['training_ns']==0
    assert report['source_sha256']==digest(E/'firin-native-v116'/'firin_v116.c')
    assert report['source_hashes']=={k:digest(V/k) for k in PIN}
    assert set(report['versions'])==set(RIVALS)
    assert report['profiles']=={'v117':PROFILE,'v125':[*PROFILE,OPT]}
    assert len(report['rows'])==27 and len(report['builds'])==9
    assert {(r['case'],r['n'],r['input']) for r in report['rows']}==expected_rows()
    assert {b['case'] for b in report['builds']}==set(CASES)
    passes={m:0 for m in COUNTS}
    for r in report['rows']:
        assert bytes.fromhex(r['checksum'])==checksum(r['case'],bytes.fromhex(r['input']))
        assert set(r['fivefold'])==set(COUNTS)-{'compile_ns'}
        for m in r['fivefold']:
            passes[m]+=verify_metric(r['results'],r['fivefold'][m],m)
    for b in report['builds']:
        assert set(b['fivefold'])=={'compile_ns'}
        passes['compile_ns']+=verify_metric(b['results'],b['fivefold']['compile_ns'],'compile_ns')
    print('V125_REPORT_VERIFIED',json.dumps(passes,sort_keys=True),flush=True)

if __name__=='__main__':
    if '--sources-only' in sys.argv:
        verify_sources()
        print('V125_FROZEN_BLOBS 8/8 MATCH',flush=True)
    else:
        verify_report(json.loads((R/'v125_report.json').read_text()))

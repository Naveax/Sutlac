"""Fail-closed diagnostic report verification for the R10 targeted gate."""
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
CASES = ('ssa_dag_1','ssa_dag_8','ssa_dag_32','ssa_dag_128','ssa_seq_1','ssa_seq_8','ssa_seq_32','ssa_seq_128','ssa_mem_1','ssa_mem_8','ssa_mem_32','ssa_mem_128','identity_factor','identity_square','identity_cross','identity_mutation','cfg_loop','cfg_backedge','ipa_projection')
from test_affine_array import PROFILE
from test_ssa_parity_v127 import OPT
LABELS = {'v117','v127',*RIVALS}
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
    assert len(rows)==57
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
        want=5*med['v127']<=med[k]
        assert goal[k]['pass'] is want
        assert goal[k]['speedup']==med[k]/med['v127']
    return all(goal[k]['pass'] for k in RIVALS)

def checksum(name,data):
    v=struct.unpack('<'+'Q'*(len(data)//8),data)
    mask=(1<<64)-1
    n=v[0]
    if name.startswith('ssa_'):
        _,kind,count=name.split('_');count=int(count)
        n,a,b,c,d,e,f,g=v;t=n
        if kind=='dag':
            for _ in range(count):t^=((a*b+c*d)&mask)^((e*f+g*n)&mask)
        elif kind=='seq':
            for _ in range(count):
                t=((((t+a)&mask)^b)*c-d+e)&mask
                t=((t^f)+g)&mask
        else:
            x=[0]*16;y=[0]*16;x[a]=c;y[b]=d
            for _ in range(count):
                t=((t+x[a])&mask)^x[a]
                y[b]=e;t=(t+y[b])&mask;x[b]=f;t^=x[a]
    elif name.startswith('identity_'):
        n,a,b=v;t=0
        for _ in range(128 if name=='identity_mutation' else 32):
            if name=='identity_square':t=(t+n*n-a*a)&mask
            elif name=='identity_cross':t=(t+(n+a)*(n+a)-(n-a)*(n-a))&mask
            else:t=(t+n*a+n*b)&mask
            n=(n+1)&mask
    elif name in ('cfg_loop','cfg_backedge'):
        n,a=v;t=7;b=3
        for _ in range(8):
            for i in range(n):
                t=(t+a if b==3 else t*19)&mask
                if name=='cfg_backedge':b=4
    elif name=='ipa_projection':
        a,b=v;t=0
        for _ in range(64):
            t=(a+1)&mask;a=(a+t)&mask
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
    assert report['profiles']=={'v117':PROFILE,'v127':[*PROFILE,OPT]}
    assert len(report['rows'])==57 and len(report['builds'])==19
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
    print('V127_REPORT_VERIFIED',json.dumps(passes,sort_keys=True),flush=True)

if __name__=='__main__':
    if '--sources-only' in sys.argv:
        verify_sources()
        print('V127_FROZEN_BLOBS 8/8 MATCH',flush=True)
    else:
        verify_report(json.loads((R/'v127_report.json').read_text()))

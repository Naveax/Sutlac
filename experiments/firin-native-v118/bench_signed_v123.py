"""R06 all-metric comparison on all 15 original GF2 rows.
No change to the scored boundaries, reference implementation, or samples."""
import hashlib,json,os,pathlib,random,struct,subprocess,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
E=R.parent
V=E/'firin-native-v110'
sys.path.insert(0,str(V))
from gf2_bench import matrices,references,source,oracle,NS
from support import pack,run,digest,host
from goal import compare,RIVALS
from final_bench import stats,compile_one,FLAGS
from native_launch import measure
PIN={
    "firin-native-v116/frozen_v110_gf2_inputs.json": "f93803ca24c30be72c054f13c62458401a20fe55",
    "firin-native-v110/gf2_bench.py": "a1b6b3360504fd5cec0ddbce2636f52d7a1a23be",
    "firin-native-v110/gf2_ref.c": "d75bf2e370d5f1c94b593980c0d4959dfa21be76",
    "firin-native-v110/gf2_ref.rs": "1baaad099e1dbda386cbadcc4ee09939f05fe1c4",
    "firin-native-v110/support.py": "6be26ecb2b9600899f751016ac96bc69b081402c",
    "firin-native-v110/final_bench.py": "33bae35e83fbe68337a4863ae630d19d5fa0aa78",
    "firin-native-v110/goal.py": "515280cf3d8a1ddf1200278be7d72298e1a1127a",
    "firin-native-v110/launch.c": "ea03c7090c1b1de26d3cb4088c81c69f3e7df41d",
    "firin-native-v110/native_launch.py": "254945ec11a8a12bfa70fe67a1ebba17aa4da5fe",
    "firin-native-v108/test_v108.py": "0a5652a9e54e2e9802e19a7b822ee7b17a3408e0"
}
LABELS=('Firin auto','Firin V108',*RIVALS)
# Historical helper labels are retained only at the helper boundary.
# Their actual identities are recorded explicitly in the report.
BASE=['--auto-v109','--floor-v116-period-adapt12','--gf2-fuse-sparse-v116']
CANDIDATE=[*BASE,'--gf2-signed-v123']
METRICS={'body_ns':101,'process_ns':31,'native_process_ns':101,'compile_ns':5}
IDENTITIES={'Firin auto':{'name':'V123','flags':CANDIDATE},'Firin V108':{'name':'V117 profile','flags':BASE}}
# Fixed independent diagnostic exponents, not part of frozen acceptance.
MASK=(1<<64)-1
DIAGNOSTIC_NS=(0xff00ff00ff00ff,0xffff0000ffff,0xf0f0f0f0f0f0f0f,0x3333333333333333,0x123456789abcdef0,0x7fffffff00000001,0x5555555555555555,0x8000000000000101)
def predicted_route(d):
    if d<=256:return 'direct'
    if MASK-d<=32:return 'inverse-direct'
    k=d.bit_length()-1;p=1<<k
    if d&(d-1) and (d-p<=255 or (k<63 and 2*p-d<=256)):return 'near'
    if d.bit_count()>32:return 'inverse-binary'
    if d.bit_count()<8 or d>=1<<63:return 'forward-binary'
    a=d>>1;b=d+a
    return 'signed' if a&(a^b) else 'forward-binary'

def diagnostic_rows():
    rng=random.Random(123040)
    f,_=matrices()
    rows=[]
    for n in DIAGNOSTIC_NS:
        x=rng.getrandbits(64)
        rows.append({'n':str(n),'input':pack([n,0,x]).hex(),'checksum':pack([oracle(f,n,x)]).hex()})
    return rows

def frozen_rows():
    for name,expected in PIN.items():
        raw=(E/name).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected,name
    rows=json.loads((E/'firin-native-v116/frozen_v110_gf2_inputs.json').read_text())['rows']
    assert [int(x['n']) for x in rows]==list(NS)
    assert len({x['input'] for x in rows})==15
    return rows

def verify(report):
    frozen=frozen_rows()
    assert report['head']==os.environ['EXPECTED'] and report['bootstrap']==os.environ['CC']
    assert report['training_ns']==0
    assert report['source_hashes']['compiler']==digest(E/'firin-native-v116/firin_v116.c')
    assert report['pinned_blobs']==PIN
    assert report['labels']==IDENTITIES
    assert set(report['versions'])==set(RIVALS)
    assert report['checks']==(15+len(DIAGNOSTIC_NS))*len(LABELS)*2
    # Recreate the independent references outside all measured boundaries.
    with tempfile.TemporaryDirectory() as tmp:
        cp,rp=references(pathlib.Path(tmp),*matrices())
        assert report['source_hashes']['c']==digest(cp)
        assert report['source_hashes']['rust']==digest(rp)
    assert report['source_hashes']['stc']==hashlib.sha256(source(False).encode()).hexdigest()
    assert len(report['rows'])==15
    assert len(report['diagnostic_rows'])==len(DIAGNOSTIC_NS)
    compile_first={k:report['rows'][0]['results'][k]['compile_ns'] for k in LABELS}
    identities={k:{m:report['rows'][0]['results'][k][m] for m in ('sha256','timed_sha256','bytes','command')} for k in LABELS}
    counts={m:0 for m in METRICS}
    for dataset,actual,expected in (('frozen',report['rows'],frozen),('diagnostic',report['diagnostic_rows'],diagnostic_rows())):
      for r,f in zip(actual,expected):
        assert all(r[k]==f[k] for k in ('n','input','checksum'))
        assert r['predicted_route']==predicted_route(int(f['n']))
        assert set(r['results'])==set(LABELS)
        for label in LABELS:
            rec=r['results'][label]
            assert rec['compile_ns']==compile_first[label]
            assert all(rec[m]==identities[label][m] for m in identities[label])
            for m,count in METRICS.items():
                rec=r['results'][label][m]
                assert len(rec['raw'])==count
                assert all(type(x)==int and x>0 for x in rec['raw'])
                assert rec==stats(rec['raw'])
        goal=compare(r['results'],True)
        assert r['goal']==goal
        if dataset=='frozen':
            for m in METRICS:counts[m]+=goal[m]['pass']
    print('V123_DIAGNOSTIC_ROWS',len(report['diagnostic_rows']),flush=True)
    print('V123_REPORT_VERIFIED',json.dumps(counts,sort_keys=True),flush=True)

def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(110110)
    frozen=frozen_rows()
    f,b=matrices();rows=[];diagnostic=[];checks=0
    versions={k:subprocess.check_output([k,'--version'],text=True).splitlines()[0] for k in RIVALS}
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);start=time.perf_counter_ns()
        cp,rp=references(p,f,b);generation=time.perf_counter_ns()-start
        src=p/'case.stc';src.write_text(source(False))
        cc=p/'firin';launcher=p/'launch';compiler=E/'firin-native-v116/firin_v116.c'
        for ex,inp in [(cc,compiler),(launcher,V/'launch.c')]:
            subprocess.run([os.environ['CC'],*FLAGS,inp,'-o',ex],check=True)
        env=dict(os.environ);timed={};ordinary={};commands={};meta={}
        for label in LABELS:
            ex=p/(label.replace(' ','_')+'raw');out=p/(label.replace(' ','_')+'wall')
            if label.startswith('Firin'):
                flags=CANDIDATE if label=='Firin auto' else BASE
                base=[cc,src,'-o']
                tc=[*base,ex,*flags,'--bench-kernel'];oc=[*base,out,*flags]
                q=subprocess.run([*tc,'--gf2-signed-v123-stats'],capture_output=True,check=True,timeout=120)
                expected=b'V123_SIGNED sites=1' if label=='Firin auto' else b'V123_SIGNED sites=0'
                assert expected in q.stderr,q.stderr
            elif label=='rustc':
                base=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',rp]
                tc=[*base,'-o',ex];oc=[*base,'--cfg','ordinary','-o',out]
            else:
                base=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',cp]
                tc=[*base,'-o',ex];oc=[*base,'-DORDINARY','-o',out]
            compile_one(tc,ex,env);timed[label]=ex;ordinary[label]=out;commands[label]=oc
        ct={k:[] for k in commands}
        for _ in range(5):
            order=list(commands);rng.shuffle(order)
            for k in order:ct[k].append(compile_one(commands[k],ordinary[k],env))
        for k in commands:
            meta[k]={'compile_ns':stats(ct[k]),'bytes':ordinary[k].stat().st_size,'sha256':digest(ordinary[k]),
                     'timed_sha256':digest(timed[k]),'command':list(map(str,commands[k]))}
        for dataset,row in [('frozen',r) for r in frozen]+[('diagnostic',r) for r in diagnostic_rows()]:
            data=bytes.fromhex(row['input']);n,i,x=struct.unpack('<3Q',data)
            assert i==0 and n==int(row['n'])
            expected=pack([oracle(f,n,x)])
            assert expected.hex()==row['checksum']
            for k in timed:
                run(timed[k],data,True,expected);assert run(ordinary[k],data,False)==expected;checks+=2
            body={k:[] for k in timed};wall={k:[] for k in timed}
            for j in range(106):
                order=list(timed);rng.shuffle(order)
                for k in order:
                    v=run(timed[k],data,True,expected)
                    if j>=5:body[k].append(v)
            for j in range(36):
                order=list(timed);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();got=run(ordinary[k],data,False);v=time.perf_counter_ns()-start
                    assert got==expected
                    if j>=5:wall[k].append(v)
            native=measure(launcher,ordinary,data,p)
            result={k:{**meta[k],'body_ns':stats(body[k]),'process_ns':stats(wall[k]),'native_process_ns':stats(native[k])} for k in timed}
            goal=compare(result,True)
            route=predicted_route(n)
            (rows if dataset=='frozen' else diagnostic).append({**row,'predicted_route':route,'results':result,'goal':goal})
            print('V123_BENCH',json.dumps({'dataset':dataset,'predicted_route':route,'n':row['n'],'p50':{m:{k:result[k][m]['median'] for k in timed} for m in METRICS},'fivefold':{m:goal[m]['pass'] for m in METRICS}}),flush=True)
        report={'head':os.environ['EXPECTED'],'bootstrap':os.environ['CC'],'host':host(),'versions':versions,'checks':checks,
                'generation_ns':generation,'training_ns':0,'pinned_blobs':PIN,
                'labels':IDENTITIES,
                'source_hashes':{'c':digest(cp),'rust':digest(rp),'stc':digest(src),'compiler':digest(compiler),'launcher':digest(launcher)},'rows':rows,'diagnostic_rows':diagnostic}
    (R/'v123_report.json').write_text(json.dumps(report,indent=2))
    verify(json.loads((R/'v123_report.json').read_text()))

if __name__=='__main__':
    if '--verify-only' in sys.argv:verify(json.loads((R/'v123_report.json').read_text()))
    else:main()

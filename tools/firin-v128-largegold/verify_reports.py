"""Independent raw report audit for the V128 diagnostic and historic guards.
No acceptance credit, retiming, discarded samples or input selection.
"""
import hashlib,json,math,os,pathlib,statistics,struct,sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
F=ROOT/'experiments'/'firin-native-v116'
H=ROOT/'tools'/'firin-v128-largegold'
PINS={'frozen_floor_inputs.json':'acd1b824d4a1f33d22a2c3149572b50e98ff930f',
      'frozen_odd_floor_inputs.json':'76bb40b5441339de0e90864f7fb5cca3c8d848eb',
      'frozen_rounded_floor_inputs.json':'5d5a7db6433e2ef84acc2735aad03bb0057b7240'}
MODES={'v80','v89','v99','v109','v116','reduce','shrd','branchless','branchless-reduce','q1-a','q1-ab','period','period-odd','period8','period16','period-adapt8','period-adapt12','period-cost12','reverse','reverse-exact12','exact12','legacy','mask128'}
BASE={'v80','v89','v99','v109','legacy','adapt12','sparse','candidate'}
HMODES=BASE|{'aa','candidate-aa','v89-aa','v99-aa','v80-aa'}
def load(path):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate key: '+k)
            d[k]=v
        return d
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
def pinned(path,sha):
    data=path.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha,path
    return load(path)
def summary(raw,n):
    assert len(raw)==n and all(type(x) is int and x>0 for x in raw)
    s=sorted(raw);m=statistics.median(s)
    return {'min':s[0],'median':m,'p95':s[math.ceil(n*.95)-1],
            'p99':s[math.ceil(n*.99)-1],'max':s[-1],
            'mad':statistics.median(abs(x-m) for x in s),'raw':raw}
def identity(r):
    assert r['head']==os.environ['EXPECTED'] and r['bootstrap']==os.environ['CC']
    assert r['host']['machine']=='x86_64' and len(r['host']['affinity'])==1
def floor(report):
    identity(report)
    data=pinned(F/'frozen_floor_inputs.json',PINS['frozen_floor_inputs.json'])
    for file,dataset in [('frozen_odd_floor_inputs.json','v116.4-odd'),('frozen_rounded_floor_inputs.json','v116.5-rounded')]:
        data[dataset]=pinned(F/file,PINS[file])
    def key(d,r):return (d,r['case'],r['n'],r['input'])
    expected={key(d,r) for d,rows in data.items() for r in rows}
    rows=report['rows'];actual={key(r['dataset'],r) for r in rows}
    assert len(expected)==len(rows)==252 and actual==expected
    for r in rows:
        assert str(struct.unpack_from('<Q',bytes.fromhex(r['input']))[0])==r['n']
        assert set(r['raw'])==set(r['summary'])==set(r['p50'])==set(r['meta'])==MODES
        for k in MODES:
            stat=summary(r['raw'][k],101)
            assert r['summary'][k]==stat and r['p50'][k]==stat['median']
            compile=r['meta'][k]['compile_ns']
            assert compile==summary(compile['raw'],5)
        assert r['meta']['legacy']['sha256']==r['meta']['v109']['sha256']
    regressions={k:[{'dataset':r['dataset'],'case':r['case'],'n':r['n'],'ratio':r['p50'][k]/r['p50']['v109']}
                   for r in rows if r['p50'][k]>1.1*r['p50']['v109']] for k in MODES}
    assert report['regressions']==regressions
    return {'rows':len(rows),'modes':len(MODES),'raw_samples':len(rows)*len(MODES)*101,
            'regressions_vs_adapt12':sum(r['p50']['mask128']>1.1*r['p50']['period-adapt12'] for r in rows),
            'regressions_vs_v109':len(regressions['mask128'])}
def historical(report):
    identity(report)
    frozen=pinned(H/'frozen_regressions.json','2ca3a8e37d960d39aff6a794eb4910c5bc459163')
    assert report['historical_head']==frozen['head'] and report['training_ns']==0 and report['samples_per_mode']==260
    rows=report['rows'];assert len(rows)==len(frozen['rows'])==3
    total=passed=0
    names={'Firin V80':'v80','Firin V89':'v89','Firin V99':'v99','Firin V109':'v109'}
    for r,record in zip(rows,frozen['rows']):
        assert all(r[k]==v for k,v in record.items())
        assert set(r['meta'])==set(r['stats'])==HMODES
        assert len(r['blocks'])==5
        raw={k:[] for k in HMODES}
        for b in r['blocks']:
            assert set(b['raw'])==set(b['p50'])==HMODES and len(b['orders'])==52
            for cycle in range(4):
                orders=b['orders'][cycle*13:(cycle+1)*13]
                assert all(len(o)==13 and set(o)==HMODES for o in orders)
                assert all({o[j] for o in orders}==HMODES for j in range(13))
            for k in HMODES:
                assert b['p50'][k]==summary(b['raw'][k],52)['median']
                raw[k].extend(b['raw'][k])
            assert b['aa_ratio']==b['p50']['aa']/b['p50']['v109']
        for k in HMODES:assert r['stats'][k]==summary(raw[k],260)
        for k,a in [('v109','aa'),('candidate','candidate-aa'),('v80','v80-aa'),('v89','v89-aa'),('v99','v99-aa')]:
            assert r['meta'][k]==r['meta'][a]
        med={k:statistics.median(v) for k,v in raw.items()}
        assert len(r['historical_replay'])==len(record['historical'])
        for g,(label,old,new) in zip(r['historical_replay'],record['historical']):
            k=names[label];assert (g['baseline'],g['old_ns'],g['new_ns'])==(k,old,new)
            assert g['block_ratios']==[b['p50']['candidate']/b['p50'][k] for b in r['blocks']]
            noise=[b['p50'][j+'-aa']/b['p50'][j] for b in r['blocks'] for j in (k,'candidate') if j!='v109']
            if k=='v109':noise.extend(b['aa_ratio'] for b in r['blocks'])
            envelope=max(1.0,*noise,*(1/max(x,1e-9) for x in noise))
            assert g['aa_envelope']==envelope and g['all_blocks_exceed_noise']==(min(g['block_ratios'])>envelope)
            assert g['same_timed_bytes']==(r['meta'][k]['timed_sha256']==r['meta']['candidate']['timed_sha256'])
            assert g['same_ordinary_bytes']==(r['meta'][k]['ordinary_sha256']==r['meta']['candidate']['ordinary_sha256'])
            want=med['candidate']<=med[k]*1.05+50
            assert g['guard_pass'] is want
            total+=1;passed+=want
    assert total==5
    return {'guards_pass':passed,'guards_total':total,'raw_samples':3*13*260}
def main():
    f=F/'v128_bench_report.json';h=H/'v128_largegold_report.json'
    report={'head':os.environ['EXPECTED'],'bootstrap':os.environ['CC'],'floor':floor(load(f)),'historical':historical(load(h)),
            'report_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (f,h)}}
    report['diagnostic_gate']='PASS' if report['floor']['regressions_vs_adapt12']==0 and report['historical']['guards_pass']==5 else 'NO-GO'
    (H/'v128_audit.json').write_text(json.dumps(report,indent=2))
    print('V128_INDEPENDENT_AUDIT',json.dumps(report),flush=True)
if __name__=='__main__':main()

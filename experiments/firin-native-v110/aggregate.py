"""Fail closed on missing data; independent V90 metrics, with frozen V80 subset."""
import json,os,pathlib,statistics,math
from fixtures import NAMES,V100_EXTRA
from goal import compare,aggregate,RIVALS
R=pathlib.Path(__file__).resolve().parent
def med(a):return statistics.median(a)
def summary(rows):
    pairs=[v for row in rows for v in row['rivals'].values()]
    return {'cases':len(rows),'fastest_pass':sum(x['pass'] for x in rows),
            'fastest_wins':sum(x['speedup']>1 for x in rows),'fastest_median':med([x['speedup'] for x in rows]),
            'all_rival_comparisons':len(pairs),'all_rival_pass':sum(x['pass'] for x in pairs),
            'all_rival_wins':sum(x['speedup']>1 for x in pairs),'all_rival_median':med([x['speedup'] for x in pairs]),
            'by_rival':{k:{'pass':sum(x['rivals'][k]['pass'] for x in rows),'wins':sum(x['rivals'][k]['speedup']>1 for x in rows),'median':med([x['rivals'][k]['speedup'] for x in rows])} for k in RIVALS}}
def verify_stats(stats,n):
    raw=stats['raw'];assert len(raw)==n and all(type(x)==int and x>0 for x in raw)
    assert stats['median']==med(raw)
def main():
    inputs=list(pathlib.Path('collected').glob('*/final_report.json'));assert len(inputs)==12,inputs
    by={}
    for path in inputs:
        o=json.loads(path.read_text());assert o['head']==os.environ['EXPECTED']
        key=(o['bootstrap'],o['shard']);assert key not in by and o['shards']==6
        assert o['checks']==144*len(o['cases'])+36*sum(n.startswith('simd_') for n in o['cases'])
        assert o['candidate_builds']==o['external_profile_training_ns']==0
        assert set(o['cases'])=={x for i,x in enumerate(NAMES) if i%6==o['shard']}
        for name,w in o['cases'].items():
            assert w['flags']==['--auto-v109'] and w['training_ns']==w['training_timed_launches']==w['unique_profiles']==0
            assert len(w['size_results'])==(1 if name=='empty' else 3)
            for label in ('Firin auto','Firin default','Firin V80','Firin V89','Firin V99',*RIVALS):
                verify_stats(w['results'][label]['compile_ns'],5)
            assert w['fivefold']==compare(w['results'],True)
            for k,v in w['size_results'].items():
                assert k==str(v['input'][0]);assert v['goal']==compare(v['results'])
                for label in ('Firin auto','Firin default','Firin V80','Firin V89','Firin V99',*RIVALS):
                    verify_stats(v['results'][label]['body_ns'],101);verify_stats(v['results'][label]['process_ns'],31)
                for label in ('Firin auto','Firin V99',*RIVALS):verify_stats(v['results'][label]['native_process_ns'],101)
        by[key]=o
    assert set(by)=={(cc,i) for cc in ('gcc','clang') for i in range(6)}
    assert len({o['compiler_source_sha256'] for o in by.values()})==1
    assert len({o['cpu_key_header_sha256'] for o in by.values()})==1
    assert len({json.dumps(o['source_hashes'],sort_keys=True) for o in by.values()})==1
    def collect(entries,subset=False):
        work=[(n,w) for o in entries for n,w in o['cases'].items() if n!='empty' and (not subset or n not in V100_EXTRA)]
        body=[v['goal']['body_ns'] for n,w in work for v in w['size_results'].values()]
        proc=[v['goal']['process_ns'] for n,w in work for v in w['size_results'].values()]
        comp=[w['fivefold']['compile_ns'] for n,w in work]
        native=[v['goal']['native_process_ns'] for n,w in work for v in w['size_results'].values()]
        v99_guard=sum(all(w['v99_guard_by_size'].values()) for n,w in work)
        v99_ratios=[v['results']['Firin V99']['body_ns']['median']/v['results']['Firin auto']['body_ns']['median'] for n,w in work for v in w['size_results'].values()]
        regression=[(n,k,v['results']['Firin V80']['body_ns']['median'],v['results']['Firin auto']['body_ns']['median']) for n,w in work for k,v in w['size_results'].items()]
        default_guard=sum(w['tuned_regression_guard'] for n,w in work)
        v80_guard=sum(all(w['v80_guard_by_size'].values()) for n,w in work)
        v89_guard=sum(all(w['v89_guard_by_size'].values()) for n,w in work)
        v89_ratios=[v['results']['Firin V89']['body_ns']['median']/v['results']['Firin auto']['body_ns']['median'] for n,w in work for v in w['size_results'].values()]
        return {'workloads':len(work),'body':summary(body),'process':summary(proc),'native_process':summary(native),'compile':summary(comp),
                'compile_including_training':summary(comp),'external_training_ns':0,
                'default_guard_pass':default_guard,'v80_guard_pass':v80_guard,'v89_guard_pass':v89_guard,'v99_guard_pass':v99_guard,'v99_body_median_speedup':med(v99_ratios),'v99_body_wins':sum(x>1 for x in v99_ratios),'v89_body_median_speedup':med(v89_ratios),'v89_body_wins':sum(x>1 for x in v89_ratios),
                'v80_size_regressions':[{ 'case':n,'size':k,'v80_ns':a,'v109_ns':b} for n,k,a,b in regression if b>a*1.05+50],
                'v80_raw_p50_slower':sum(b>a for n,k,a,b in regression),
                'performance_gate':'PASS' if all(x['pass'] for x in body+proc+native+comp) and default_guard==v80_guard==v89_guard==v99_guard==len(work) else 'NO-GO'}
    allrows=collect(by.values());frozen=collect(by.values(),True)
    assert allrows['workloads']==2*(len(NAMES)-1)
    vendors={o['host']['vendor'] for o in by.values()}
    coverage={'vendors':sorted(vendors),'intel_and_amd':{'GenuineIntel','AuthenticAMD'}<=vendors,
              'avx512_host':any('avx512f' in o['host']['flags'] for o in by.values()),'avx2_host':any('avx2' in o['host']['flags'] for o in by.values())}
    result={'head':os.environ['EXPECTED'],'checks':sum(o['checks'] for o in by.values()),'coverage':coverage,
            'all':allrows,'frozen_v90_workloads':frozen,'by_vendor':{v:collect([o for o in by.values() if o['host']['vendor']==v]) for v in vendors},
            'hosts':[{k:o[k] for k in ('bootstrap','shard','host','versions','compiler_source_sha256')} for o in by.values()]}
    gfpaths=list(pathlib.Path('collected').glob('*/gf2_report.json'));assert len(gfpaths)==2,gfpaths
    gf=[json.loads(x.read_text()) for x in gfpaths]
    assert {x['bootstrap'] for x in gf}=={'gcc','clang'} and all(x['head']==os.environ['EXPECTED'] and x['training_ns']==0 for x in gf)
    assert len({json.dumps(x['source_hashes'],sort_keys=True) for x in gf})==1
    ns=('0','1','8','256','257','1024','32749','1048576','1099511627776','9223372036854775808','9223372036854775815','9223372036854775807','18446744073709551582','18446744073709551614','18446744073709551615')
    for o in gf:
        assert tuple(w['n'] for w in o['rows'])==ns and o['checks']==2*7*len(ns)
        for w in o['rows']:
            assert w['goal']==compare(w['results'],True)
            for label in ('Firin auto','Firin V108',*RIVALS):
                for metric,num in (('body_ns',101),('process_ns',31),('native_process_ns',101),('compile_ns',5)):
                    verify_stats(w['results'][label][metric],num)
            assert all(w['results'][k]['compile_ns']==o['rows'][0]['results'][k]['compile_ns'] for k in w['results'])
    gmetrics={m:summary([w['goal'][m] for o in gf for w in o['rows']]) for m in ('body_ns','process_ns','native_process_ns')}
    gmetrics['compile_ns']=summary([o['rows'][0]['goal']['compile_ns'] for o in gf])
    gmetrics['checks']=sum(o['checks'] for o in gf);gmetrics['source_generation_ns']=[o['generation_ns'] for o in gf]
    gmetrics['performance_gate']='PASS' if all(w['goal'][m]['pass'] for o in gf for w in o['rows'] for m in ('body_ns','process_ns','native_process_ns','compile_ns')) else 'NO-GO'
    result['gf2']=gmetrics
    result['overall_gate']='PASS' if allrows['performance_gate']=='PASS' and gmetrics['performance_gate']=='PASS' and all(coverage[k] for k in ('intel_and_amd','avx512_host','avx2_host')) else 'NO-GO'
    (R/'aggregate_report.json').write_text(json.dumps(result,indent=2))
    print('V110_FINAL '+json.dumps({k:v for k,v in result.items() if k not in ('hosts','by_vendor') and k!='frozen_v90_workloads'}),flush=True)
if __name__=='__main__':main()

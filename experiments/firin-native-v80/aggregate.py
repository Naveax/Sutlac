"""Fail closed on missing/duplicated cases; report strict goal independently of CI."""
import json,os,pathlib
from fixtures import NAMES
from goal import aggregate
R=pathlib.Path(__file__).resolve().parent
def main():
    inputs=list(pathlib.Path('collected').glob('*/final_report.json'))
    assert len(inputs)==12,inputs
    by={}
    for path in inputs:
        o=json.loads(path.read_text())
        assert o['head']==os.environ['EXPECTED']
        key=(o['bootstrap'],o['shard'])
        assert key not in by and o['shards']==6
        assert o['checks']==108*len(o['cases'])+36*sum(n.startswith('simd_') for n in o['cases'])
        assert o['candidate_builds']==0
        assert set(o['cases'])=={x for i,x in enumerate(NAMES) if i%6==o['shard']}
        by[key]=o
    assert set(by)=={(cc,i) for cc in ('gcc','clang') for i in range(6)}
    goals={}
    for cc in ('gcc','clang'):
        merged={}
        for i in range(6):merged.update(by[cc,i]['cases'])
        assert set(merged)==set(NAMES)
        goals[cc]=aggregate(merged)
    cold={cc:sum(x['cold_compile_speedup']>=5 for i in range(6) for n,x in by[cc,i]['cases'].items() if n!='empty') for cc in ('gcc','clang')}
    vendors={o['host']['vendor'] for o in by.values()}
    coverage={'vendors':sorted(vendors),'intel_and_amd':{'GenuineIntel','AuthenticAMD'}<=vendors,'avx512_host':any('avx512f' in o['host']['flags'] for o in by.values()),'avx2_host':any('avx2' in o['host']['flags'] for o in by.values())}
    result={'coverage':coverage,'cold_compile_pass':cold,'head':os.environ['EXPECTED'],'hosts':[{k:o[k] for k in ('bootstrap','shard','host','versions','compiler_source_sha256')} for o in by.values()],'checks':sum(o['checks'] for o in by.values()),'candidate_builds':sum(o['candidate_builds'] for o in by.values()),'goals':goals,'runtime_gate':'PASS' if all(x['runtime_gate']=='PASS' for x in goals.values()) else 'NO-GO','compile_gate':'PASS' if all(x['compile_gate']=='PASS' for x in goals.values()) else 'NO-GO'}
    result['missing_coverage']=[k for k in ('intel_and_amd','avx512_host','avx2_host') if not coverage[k]]
    result['overall_gate']='PASS' if result['runtime_gate']==result['compile_gate']=='PASS' and sum(cold.values())==2*(len(NAMES)-1) and all(coverage[k] for k in ('intel_and_amd','avx512_host','avx2_host')) else 'NO-GO'
    (R/'aggregate_report.json').write_text(json.dumps(result,indent=2))
    print('V80_FINAL '+json.dumps(result),flush=True)
if __name__=='__main__':main()

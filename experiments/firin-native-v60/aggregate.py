"""Fail closed on missing/duplicated cases; report strict goal independently of CI."""
import json,os,pathlib
from fixtures import NAMES
from goal import aggregate
R=pathlib.Path(__file__).resolve().parent
def main():
    inputs=list(pathlib.Path('collected').glob('*/final_report.json'))
    assert len(inputs)==8,inputs
    by={}
    for path in inputs:
        o=json.loads(path.read_text())
        assert o['head']==os.environ['EXPECTED']
        key=(o['bootstrap'],o['shard'])
        assert key not in by and o['shards']==4
        assert o['checks']==108*len(o['cases'])
        assert set(o['cases'])=={x for i,x in enumerate(NAMES) if i%4==o['shard']}
        by[key]=o
    assert set(by)=={(cc,i) for cc in ('gcc','clang') for i in range(4)}
    goals={}
    for cc in ('gcc','clang'):
        merged={}
        for i in range(4):merged.update(by[cc,i]['cases'])
        assert set(merged)==set(NAMES)
        goals[cc]=aggregate(merged)
    cold={cc:sum(x['cold_compile_speedup']>=5 for i in range(4) for n,x in by[cc,i]['cases'].items() if n!='empty') for cc in ('gcc','clang')}
    result={'cold_compile_pass':cold,'head':os.environ['EXPECTED'],'hosts':[{k:o[k] for k in ('bootstrap','shard','host','versions','compiler_source_sha256')} for o in by.values()],'checks':sum(o['checks'] for o in by.values()),'candidate_builds':sum(o['candidate_builds'] for o in by.values()),'goals':goals,'runtime_gate':'PASS' if all(x['runtime_gate']=='PASS' for x in goals.values()) else 'NO-GO','compile_gate':'PASS' if all(x['compile_gate']=='PASS' for x in goals.values()) else 'NO-GO'}
    (R/'aggregate_report.json').write_text(json.dumps(result,indent=2))
    print('V60_FINAL '+json.dumps(result),flush=True)
if __name__=='__main__':main()

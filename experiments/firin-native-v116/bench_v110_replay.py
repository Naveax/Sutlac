"""Frozen V110 replay, balanced order, byte-identical A/A controls.
No training, no post-hoc sample deletion, no performance promotion."""
import json,os,pathlib,random,shutil,statistics,struct,subprocess,sys,tempfile
from test_v116 import build
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from fixtures import fixture
from support import run,host,digest
from final_bench import stats,compile_one
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(116110);frozen=json.loads((R/'frozen_v110_regressions.json').read_text())
    assert len(frozen['rows'])==5 and sum(len(r['historical']) for r in frozen['rows'])==10
    rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);ccs={v:p/f'cc{v}' for v in (80,89,99,109,116)}
        for v,cc in ccs.items():build(cc,v)
        compiler_hashes={str(v):digest(cc) for v,cc in ccs.items()}
        for record in frozen['rows']:
            name=record['case'];data=bytes.fromhex(record['input'])
            assert struct.unpack_from('<Q',data)[0]==int(record['n'])
            src=p/'case.stc';src.write_text(fixture(name))
            modes={'v80':(80,['--auto-math']),'v89':(89,['--auto-v89']),'v99':(99,['--auto-v99']),'v109':(109,['--auto-v109']),'legacy':(116,['--auto-v109']),'adapt8':(116,['--auto-v109','--floor-v116-period-adapt8']),'adapt12':(116,['--auto-v109','--floor-v116-period-adapt12']),'cost12':(116,['--auto-v109','--floor-v116-period-cost12'])}
            ref=p/'ref';ref.unlink(missing_ok=True)
            compile_one([ccs[109],src,'-o',ref,'--no-opt'],ref,dict(os.environ))
            expected=run(ref,data,False)
            bins={};meta={}
            for label,(v,flags) in modes.items():
                ex=p/label;ordinary=p/(label+'-ordinary')
                compile_one([ccs[v],src,'-o',ex,*flags,'--bench-kernel'],ex,dict(os.environ))
                compile_one([ccs[v],src,'-o',ordinary,*flags],ordinary,dict(os.environ))
                assert run(ordinary,data,False)==expected
                bins[label]=ex
                meta[label]={'timed_sha256':digest(ex),'ordinary_sha256':digest(ordinary),'bytes':ex.stat().st_size}
            clone=p/'v109-aa';shutil.copy2(bins['v109'],clone);bins['aa']=clone
            assert clone.read_bytes()==bins['v109'].read_bytes()==bins['legacy'].read_bytes()
            meta['aa']=dict(meta['v109'])
            for ex in bins.values():run(ex,data,True,expected)
            labels=list(bins);blocks=[];raw={k:[] for k in labels}
            # Each randomized cycle visits every ordinal position exactly
            # once per label. Preserve individual rounds and block medians.
            for block in range(5):
                vals={k:[] for k in labels};orders=[]
                for cycle in range(4):
                    order=labels[:];rng.shuffle(order)
                    rotations=list(range(len(order)));rng.shuffle(rotations)
                    for off in rotations:
                        seq=order[off:]+order[:off];orders.append(seq)
                        for k in seq:vals[k].append(run(bins[k],data,True,expected))
                for k in labels:raw[k].extend(vals[k])
                med={k:statistics.median(vals[k]) for k in labels}
                blocks.append({'orders':orders,'raw':vals,'p50':med,'aa_ratio':med['aa']/max(1,med['v109'])})
            med={k:statistics.median(raw[k]) for k in labels}
            aa=[b['aa_ratio'] for b in blocks]
            comparisons={}
            for k in labels:
                ratios=[b['p50'][k]/max(1,b['p50']['v109']) for b in blocks]
                comparisons[k]={'ratio_of_medians':med[k]/max(1,med['v109']),'block_ratios':ratios,'all_blocks_over_10pct':all(x>1.1 for x in ratios),'aa_envelope_exceeded':min(ratios)>max(1.0,*aa,*(1/max(x,1e-9) for x in aa))}
            row={**record,'source_sha256':digest(src),'checksum':expected.hex(),'meta':meta,'blocks':blocks,'stats':{k:stats(v) for k,v in raw.items()},'comparison':comparisons}
            rows.append(row)
            print('V110_REPLAY',json.dumps({'case':name,'n':record['n'],'p50':med,'aa_blocks':aa,'timed_hashes':{k:v['timed_sha256'] for k,v in meta.items()},'comparisons':comparisons}),flush=True)
    report={'head':os.getenv('EXPECTED','local'),'historical_head':frozen['head'],'bootstrap':os.getenv('CC','cc'),'host':host(),'compiler_hashes':compiler_hashes,'samples_per_mode':5*4*len(labels),'training_ns':0,'rows':rows,'acceptance':'diagnostic only; no historical host identity claim'}
    (R/'v110_replay_report.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()

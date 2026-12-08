"""Same-host targeted V110 regression reproducer; fixed source, no training."""
import json,os,pathlib,random,statistics,struct,subprocess,sys,tempfile,time
from test_v116 import build,pack,fixture,words_for,expected,MASK
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from final_bench import stats,compile_one
from support import run,host,digest
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(116117);rows=[]
    frozen=json.loads((R/'frozen_floor_inputs.json').read_text())
    assert set(frozen)=={'v116','v116.1'} and all(len(v)==63 for v in frozen.values())
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);binscc={v:p/f'cc{v}' for v in (80,89,99,109,116)}
        for v,cc in binscc.items():build(cc,v)
        src=p/'case.stc';env=dict(os.environ)
        for name in ('largegold','large22','largeneg','scheduled','scheduled_zero','scheduled_one','scheduled_negative','scheduled_pow2','scheduled_negpow2'):
            src.write_text(fixture(name));bins={};commands={};meta={}
            modes=[('v80',80,['--auto-math']),('v89',89,['--auto-v89']),('v99',99,['--auto-v99']),('v109',109,['--auto-v109']),('v116',116,['--auto-v109','--floor-v116','--floor-v116-stats'])]
            for suffix in ('reduce','shrd','branchless','branchless-reduce','q1-a','q1-ab'):
                modes.append((suffix,116,['--auto-v109','--floor-v116-'+suffix,'--floor-v116-stats']))
            modes.append(('legacy',116,['--auto-v109']))
            for label,v,flags in modes:
                ex=p/label;bins[label]=ex;commands[label]=[binscc[v],src,'-o',ex,*flags,'--bench-kernel']
            ct={k:[] for k in bins}
            for _ in range(5):
                order=list(bins);rng.shuffle(order)
                for k in order:ct[k].append(compile_one(commands[k],bins[k],env))
            for k in bins:meta[k]={'bytes':bins[k].stat().st_size,'sha256':digest(bins[k]),'compile_ns':stats(ct[k])}
            assert bins['legacy'].read_bytes()==bins['v109'].read_bytes(), name
            disassembly={}
            for k in bins:
                disassembly[k]=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',str(bins[k])],text=True)
            (R/('disasm_'+name+'.json')).write_text(json.dumps(disassembly))
            for dataset,records in frozen.items():
              cases=[row for row in records if row['case']==name]
              assert len(cases)==7
              for record in cases:
                data=bytes.fromhex(record['input']);v=struct.unpack('<5Q',data);n=v[0]
                assert str(n)==record['n']
                want=pack((expected(n,0,*v[1:],0,0)[-1],))
                vals={k:[] for k in bins}
                for j in range(106):
                    order=list(bins);rng.shuffle(order)
                    for k in order:
                        ns=run(bins[k],data,True,want)
                        if j>=5:vals[k].append(ns)
                row={'dataset':dataset,'case':name,'n':str(n),'input':data.hex(),'p50':{k:statistics.median(v) for k,v in vals.items()},'meta':meta,'raw':vals,'summary':{k:stats(v) for k,v in vals.items()}}
                rows.append(row);print('V116_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','meta','summary')}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'host':host(),'rows':rows,'regressions':{k:[{'dataset':row['dataset'],'case':row['case'],'n':row['n'],'ratio':row['p50'][k]/row['p50']['v109']} for row in rows if row['p50'][k]>1.1*row['p50']['v109']] for k in rows[0]['p50']}},indent=2))
if __name__=='__main__':main()

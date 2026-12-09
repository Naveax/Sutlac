"""R03 targeted frozen-input comparison. Diagnostic, not full acceptance."""
import json, os, pathlib, random, subprocess, tempfile
from test_affine_array import (NAMES, fixture, words_for, sizes, pack, run,
    digest, host, FLAGS, stats, compile_one, compile_stc, PROFILE, RIVALS, R, E, V)
from test_dual_native import OPT, STATS

def main():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    rows = []
    order_rng = random.Random(120122)
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp)
        cc = p/'firin'
        subprocess.run([os.getenv('CC','gcc'), *FLAGS, E/'firin-native-v116'/'firin_v116.c','-o',cc],check=True)
        for case,name in enumerate(NAMES):
            if name not in ('dual_same','dual_different','dual_adjacent'): continue
            source = fixture(name)
            oracle,_ = compile_stc(cc,p,source,['--no-opt'],'oracle')
            bins,ordinary,meta = {},{},{}
            for label,flags in [('v117',PROFILE),('v120',[*PROFILE,OPT])]:
                bins[label],log = compile_stc(cc,p,source,[*flags,'--bench-kernel',STATS],label)
                assert (b'V120_DUAL sites=1' if label=='v120' else b'V120_DUAL sites=0') in log,log
                ordinary[label],_ = compile_stc(cc,p,source,flags,label+'-ordinary')
            env = dict(os.environ, CASE=str(case))
            for label in RIVALS:
                ex,out = p/label,p/(label+'-ordinary')
                if label=='rustc':
                    base=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',V/'reference.rs']
                    tc=[*base,'-o',ex];oc=[*base,'--cfg','ordinary','-o',out]
                else:
                    base=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',f'-DCASE={case}',V/'reference.c']
                    tc=[*base,'-o',ex];oc=[*base,'-DORDINARY','-o',out]
                compile_one(tc,ex,env);compile_one(oc,out,env)
                bins[label]=ex;ordinary[label]=out
            for k in bins:
                meta[k]={'timed_sha256':digest(bins[k]),'ordinary_sha256':digest(ordinary[k]),'ordinary_bytes':ordinary[k].stat().st_size}
            local=random.Random(35035+case);tr,ho,fin=sizes(name)
            for n in (*tr,*ho): words_for(name,n,local)
            inputs=[words_for(name,n,local) for n in fin]
            for v in inputs:
                data=pack(v);want=run(oracle,data,False)
                for k in bins:
                    assert run(ordinary[k],data,False)==want
                    run(bins[k],data,True,want)
            for v in inputs[-3:]:
                data=pack(v);want=run(oracle,data,False)
                samples={k:[] for k in bins}
                for j in range(106):
                    order=list(bins);order_rng.shuffle(order)
                    for k in order:
                        ns=run(bins[k],data,True,want)
                        if j>=5:samples[k].append(ns)
                summary={k:stats(v) for k,v in samples.items()}
                p50={k:v['median'] for k,v in summary.items()}
                ratios={k:p50[k]/p50['v120'] if p50['v120'] else None for k in RIVALS}
                row={'case':name,'n':str(v[0]),'input':data.hex(),'checksum':want.hex(),'p50':p50,'stats':summary,'samples':samples,'meta':meta,'ratios':ratios,'fivefold':p50['v120']>0 and all(5*p50['v120']<=p50[k] for k in RIVALS)}
                rows.append(row)
                print('V120_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('stats','samples','meta')}),flush=True)
        assert len(rows)==9
        (R/'v120_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'host':host(),'source_sha256':digest(E/'firin-native-v116'/'firin_v116.c'),'training_ns':0,'rows':rows},indent=2))

if __name__=='__main__':main()

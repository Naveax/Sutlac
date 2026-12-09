"""R09 targeted frozen-input comparison of all four original metrics.
Diagnostic only: not a replacement for the independent aggregate gate."""
import json, os, pathlib, random, subprocess, tempfile, time
from test_affine_array import (NAMES, fixture, words_for, sizes, pack, run,
    digest, host, FLAGS, stats, compile_one, compile_stc, PROFILE, RIVALS, R, E, V)
from test_xor_phase_v126 import OPT, STATS
from verify_xor_phase_report import verify_sources, CASES, checksum, shard_cases, diagnostics, route
from native_launch import measure

METRICS=('body_ns','process_ns','native_process_ns','compile_ns')

def compare(results, metrics):
    return {m:{k:{'speedup':results[k][m]['median']/results['v126'][m]['median'],
                  'pass':5*results['v126'][m]['median']<=results[k][m]['median']}
               for k in RIVALS} for m in metrics}

def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    verify_sources()
    rows=[]; builds=[]; rng=random.Random(35035)
    selected=shard_cases(int(os.environ.get('SHARD','0')))
    versions={k:subprocess.check_output([k,'--version'],text=True).splitlines()[0] for k in RIVALS}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'firin';launcher=p/'launch'
        subprocess.run([os.getenv('CC','gcc'),*FLAGS,E/'firin-native-v116'/'firin_v116.c','-o',cc],check=True)
        subprocess.run([os.getenv('CC','gcc'),*FLAGS,V/'launch.c','-o',launcher],check=True)
        for case,name in enumerate(NAMES):
            if name not in selected:continue
            source=fixture(name)
            oracle,_=compile_stc(cc,p,source,['--no-opt'],'oracle')
            src=p/'case.stc'
            bins={};ordinary={};commands={};meta={}
            env=dict(os.environ,CASE=str(case))
            sites={}
            for label,flags in [('v117',PROFILE),('v126',[*PROFILE,OPT])]:
                bins[label],log=compile_stc(cc,p,source,[*flags,'--bench-kernel',STATS],label)
                import re
                match=re.search(rb'V126_XOR_PHASE sites=(\d+)',log)
                assert match,log
                sites[label]=int(match[1])
                assert sites[label] in (0,1) and (label!='v117' or sites[label]==0),log
                if label=='v126' and name in ('super45','super81'):assert sites[label]==1,log
                ordinary[label],_=compile_stc(cc,p,source,flags,label+'-ordinary')
                commands[label]=[cc,src,'-o',ordinary[label],*flags]
            for label in RIVALS:
                ex,out=p/label,p/(label+'-ordinary')
                if label=='rustc':
                    base=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',V/'reference.rs']
                    tc=[*base,'-o',ex];oc=[*base,'--cfg','ordinary','-o',out]
                else:
                    base=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',f'-DCASE={case}',V/'reference.c']
                    tc=[*base,'-o',ex];oc=[*base,'-DORDINARY','-o',out]
                compile_one(tc,ex,env);compile_one(oc,out,env)
                bins[label]=ex;ordinary[label]=out;commands[label]=oc
            compile_times={k:[] for k in commands};crng=random.Random(100000+case)
            for _ in range(5):
                order=list(commands);crng.shuffle(order)
                for k in order:compile_times[k].append(compile_one(commands[k],ordinary[k],env))
            for k in commands:
                meta[k]={'compile_ns':stats(compile_times[k]),'timed_sha256':digest(bins[k]),
                         'ordinary_sha256':digest(ordinary[k]),'ordinary_bytes':ordinary[k].stat().st_size,
                         'command':[str(x) for x in commands[k]]}
            builds.append({'case':name,'results':meta,'fivefold':compare(meta,('compile_ns',))})
            local=random.Random(35035+case);tr,ho,fin=sizes(name)
            for n in (*tr,*ho):words_for(name,n,local)
            inputs=[words_for(name,n,local) for n in fin]
            for v in inputs+diagnostics(name):
                data=pack(v);want=checksum(name,data)
                assert run(oracle,data,False)==want
                for k in bins:
                    assert run(ordinary[k],data,False)==want
                    run(bins[k],data,True,want)
            # Native helper accepts these historical keys. Alias only the
            # labels, not the executable, measurement boundary or samples.
            native_bins={'Firin auto':ordinary['v126'],'Firin V108':ordinary['v117'],
                         **{k:ordinary[k] for k in RIVALS}}
            for dataset,v in [('frozen',x) for x in (inputs[-2],inputs[-3],inputs[-1])]+[('diagnostic',x) for x in diagnostics(name)]:
                data=pack(v);want=checksum(name,data)
                body={k:[] for k in bins};process={k:[] for k in bins}
                for j in range(106):
                    order=list(bins);rng.shuffle(order)
                    for k in order:
                        ns=run(bins[k],data,True,want)
                        if j>=5:body[k].append(ns)
                for j in range(36):
                    order=list(bins);rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();got=run(ordinary[k],data,False);ns=time.perf_counter_ns()-start
                        assert got==want
                        if j>=5:process[k].append(ns)
                native=measure(launcher,native_bins,data,p)
                native['v126']=native.pop('Firin auto');native['v117']=native.pop('Firin V108')
                assert all(len(body[k])==101 and len(process[k])==31 and len(native[k])==101 for k in bins)
                results={k:{'body_ns':stats(body[k]),'process_ns':stats(process[k]),
                            'native_process_ns':stats(native[k])} for k in bins}
                goal=compare(results,METRICS[:3])
                row={'dataset':dataset,'route_model':route(name,v,sites['v126']),'sites':sites['v126'],'case':name,'n':str(v[0]),'input':data.hex(),'checksum':want.hex(),'results':results,'fivefold':goal}
                rows.append(row)
                print('V126_BENCH',json.dumps({'dataset':dataset,'route_model':row['route_model'],'case':name,'n':str(v[0]),
                    'p50':{m:{k:results[k][m]['median'] for k in bins} for m in METRICS[:3]},
                    'fivefold':{m:all(g['pass'] for g in goal[m].values()) for m in goal}}),flush=True)
        assert len(rows)==3*len(selected)+sum(len(diagnostics(x)) for x in selected) and len(builds)==len(selected)
        report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'host':host(),
                'versions':versions,'shard':int(os.environ.get('SHARD','0')),'profiles':{'v117':PROFILE,'v126':[*PROFILE,OPT]},'source_sha256':digest(E/'firin-native-v116'/'firin_v116.c'),
                'launcher_sha256':digest(launcher),'training_ns':0,'builds':builds,'rows':rows,
                'source_hashes':{f:digest(V/f) for f in ('reference.c','reference.rs','fixtures.py','final_bench.py','support.py','goal.py','launch.c','native_launch.py')}}
        (R/'v126_report.json').write_text(json.dumps(report,indent=2))
        print('V126_COMPILE',json.dumps([{'case':b['case'],'fivefold':all(x['pass'] for x in b['fivefold']['compile_ns'].values())} for b in builds]),flush=True)

if __name__=='__main__':main()

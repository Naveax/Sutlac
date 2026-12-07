"""Fivefold: same-runner final independent comparison, no performance claims by CI success alone."""
import hashlib,json,math,os,pathlib,random,statistics,subprocess,sys,tempfile,time
from fixtures import NAMES,fixture,words_for
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from profile_select import train,apply,pack,run,digest,host
from goal import compare,aggregate
P=R.parent/'firin-native-v59'
OLD=R.parent/'firin-native-v49'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def stats(v):
    s=sorted(v);m=statistics.median(s)
    return {'min':s[0],'median':m,'p95':s[math.ceil(.95*len(s))-1],'p99':s[math.ceil(.99*len(s))-1],'max':s[-1],'mad':statistics.median(abs(x-m) for x in s),'raw':v}
def compile_one(cmd,exe,env):
    exe.unlink(missing_ok=True);start=time.perf_counter_ns()
    subprocess.run(cmd,check=True,capture_output=True,timeout=120,env=env)
    return time.perf_counter_ns()-start
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(35035)
    versions={cc:subprocess.check_output([cc,'--version'],text=True).splitlines()[0] for cc in ('gcc','clang','g++','clang++','rustc')}
    reports={};checks=0
    shard=int(os.getenv('SHARD','0'));shards=int(os.getenv('SHARDS','1'))
    assert 0<=shard<shards
    cases=[(i,name) for i,name in enumerate(NAMES) if i%shards==shard]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);firin=p/'firin';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,P/'firin_v59.c','-o',firin],check=True)
        legacy=p/'firin-v49';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,OLD/'firin_v49.c','-o',legacy],check=True)
        identity={'compiler_sha256':digest(firin),'compiler_source_sha256':digest(P/'firin_v59.c'),'legacy_compiler_sha256':digest(legacy),'legacy_source_sha256':digest(OLD/'firin_v49.c'),'host':host()}
        for case,name in cases:
            rng=random.Random(35035+case)
            src=p/(name+'.stc');src.write_text(fixture(name))
            def words(n):return words_for(name,n,rng)
            split={'train':[words(n) for n in (257,4096,12000)],'holdout':[words(n) for n in (17,7001,16000)]}
            final=[words(n) for n in ((0,1,2,1048576,4194304,16777216) if name.startswith('large') else (0,1,2,127,20000,32749))]
            assert len({pack(x) for x in split['train']+split['holdout']+final})==12
            corpus=p/(name+'.json');corpus.write_text(json.dumps(split));prof=R/(name+'_profile.json')
            t0=time.perf_counter_ns();profile=train(firin,src,corpus,prof,15,31);training_ns=time.perf_counter_ns()-t0
            ref=p/(name+'-ref');subprocess.run([firin,src,'-o',ref,'--no-opt'],check=True)
            approved=p/(name+'-applied');apply(firin,src,prof,approved)
            timed={};ordinary={};meta={}
            env=dict(os.environ,CASE=str(case))
            assert len(profile['candidate_flags'])==510
            for label,compiler,flags in [('Firin default',firin,[]),('Firin tuned',firin,profile['approved_flags']),('Firin no-opt',firin,['--no-opt']),('Firin V49',legacy,[])]:
                ex=p/(name+label.replace(' ','_')+'-raw');out=p/(name+label.replace(' ','_')+'-ordinary')
                base=[compiler,src,'-o'];tc=[*base,ex,'--bench-kernel',*flags];oc=[*base,out,*flags]
                compile_one(tc,ex,env);ct=[compile_one(oc,out,env) for _ in range(5)]
                timed[label]=ex;ordinary[label]=out
                meta[label]={'compile_ns':stats(ct),'bytes':out.stat().st_size,'sha256':digest(out),'command':[str(x) for x in oc]}
            assert digest(ordinary['Firin tuned'])==digest(approved)
            for cc in ('gcc','clang','g++','clang++','rustc'):
                ex=p/(name+cc+'-raw');out=p/(name+cc+'-ordinary')
                if cc=='rustc':
                    base=[cc,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',R/'reference.rs']
                    tc=[*base,'-o',ex];oc=[*base,'--cfg','ordinary','-o',out]
                else:
                    base=[cc,'-O3','-march=native','-x','c++' if '++' in cc else 'c','-std=c++20' if '++' in cc else '-std=c17',f'-DCASE={case}',R/'reference.c']
                    tc=[*base,'-o',ex];oc=[*base,'-DORDINARY','-o',out]
                compile_one(tc,ex,env);ct=[compile_one(oc,out,env) for _ in range(5)]
                timed[cc]=ex;ordinary[cc]=out
                meta[cc]={'compile_ns':stats(ct),'bytes':out.stat().st_size,'sha256':digest(out),'command':[str(x) for x in oc]}
            for x in final:
                data=pack(x);expected=run(ref,data,False)
                for label in timed:
                    run(timed[label],data,True,expected)
                    assert run(ordinary[label],data,False)==expected,(name,label,x)
                    checks+=2
            # no-opt remains an oracle; do not put its potentially very
            # slow 4096*N loop in the repeated timing competition.
            timing_labels=[k for k in timed if k!='Firin no-opt']
            def sample(words):
                data=pack(words);expected=run(ref,data,False)
                body={k:[] for k in timing_labels};process={k:[] for k in timing_labels}
                for i in range(106):
                    order=timing_labels[:];rng.shuffle(order)
                    for k in order:
                        ns=run(timed[k],data,True,expected)
                        if i>=5:body[k].append(ns)
                for i in range(36):
                    order=timing_labels[:];rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();got=run(ordinary[k],data,False);ns=time.perf_counter_ns()-start
                        assert got==expected
                        if i>=5:process[k].append(ns)
                return {k:{'body_ns':stats(body[k]),'process_ns':stats(process[k])} for k in timing_labels},expected
            # Prespecified independent final input sizes; no retuning.
            primary,expected=sample(final[-2])
            by_size={str(final[-2][0]):{'input':final[-2],'results':primary,'goal':compare(primary)}}
            if name!='empty':
                for words0 in (final[-3],final[-1]):
                    samples,_=sample(words0)
                    by_size[str(words0[0])]={'input':words0,'results':samples,'goal':compare(samples)}
            result={k:{**meta[k],**primary[k]} for k in timing_labels}
            result['Firin no-opt']=meta['Firin no-opt']
            best=min(result[k]['body_ns']['median'] for k in ('gcc','clang','g++','clang++','rustc'))
            default=result['Firin default']['body_ns']['median'];tuned=result['Firin tuned']['body_ns']['median']
            old=result['Firin V49']['body_ns']['median']
            ratio=tuned/max(1,best);guard=all(v['results']['Firin tuned']['body_ns']['median']<=v['results']['Firin default']['body_ns']['median']*1.05+50 for v in by_size.values())
            row={'profile':profile['approved_mode'],'flags':profile['approved_flags'],'training_ns':training_ns,'training_timed_launches':profile['training_timed_launches'],'unique_profiles':profile['unique_timed_binaries'],'profile_sha256':digest(prof),'final_inputs':final,'timed_input':final[-2],'checksum':expected.hex(),'rival_best_ns':best,'v49_ns':old,'tuned_vs_v49_ratio':tuned/max(1,old),'tuned_vs_best_ratio':ratio,'tuned_regression_guard':guard,'parity_within_5pct':ratio<=1.05,'results':result,'size_results':by_size,'fivefold':compare(result,include_compile=True),'cold_compile_ns':training_ns+result['Firin tuned']['compile_ns']['median'],'cold_compile_speedup':min(result[k]['compile_ns']['median'] for k in ('gcc','clang','g++','clang++','rustc'))/(training_ns+result['Firin tuned']['compile_ns']['median'])}
            reports[name]=row
            print('FINAL_CASE '+json.dumps({'name':name,'profile':row['profile'],'default_ns':default,'tuned_ns':tuned,'v49_ns':old,'rival_best_ns':best,'parity':row['parity_within_5pct'],'guard':guard,'fivefold':row['fivefold'],'cold_compile_speedup':row['cold_compile_speedup'],'training_ns':training_ns,'size_goals':{k:v['goal'] for k,v in by_size.items()}}),flush=True)
    # Empty is calibration, not a performance workload.
    assert checks==108*len(cases),(checks,len(reports))
    work=[v for k,v in reports.items() if k!='empty']
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'shard':shard,'shards':shards,**identity,'versions':versions,'source_hashes':{x.name:digest(x) for x in (R/'reference.c',R/'reference.rs',R/'fixtures.py',R/'final_bench.py',R/'profile_select.py',R/'goal.py')},'checks':checks,'candidate_builds':510*len(cases),'body_samples':101,'process_samples':31,'compile_samples':5,'workloads':len(work),'parity_count':sum(v['parity_within_5pct'] for v in work),'profile_guard_count':sum(v['tuned_regression_guard'] for v in work),'v49_within_5pct_count':sum(v['tuned_vs_v49_ratio']<=1.05 for v in work),'legacy_parity_gate':'PASS' if all(v['parity_within_5pct'] and v['tuned_regression_guard'] for v in work) else 'NO-GO','method':'each case same pinned runner, disjoint train/holdout/final inputs; CLOCK_MONOTONIC_RAW body incl overhead, ordinary process wall incl launch and I/O, compile wall incl compiler launch, randomized order, no subtraction; C/C++/Rust use hand-equivalent closed forms, wrapper/call overhead differs; parity threshold is within 5% of fastest rival median; not a universal language ranking','fivefold_goal':aggregate(reports),'cases':reports}
    report['performance_gate']=report['fivefold_goal']['runtime_gate']
    (R/'final_report.json').write_text(json.dumps(report,indent=2))
    print('FINAL_REPORT '+json.dumps({k:v for k,v in report.items() if k!='cases'}),flush=True)
if __name__=='__main__':main()

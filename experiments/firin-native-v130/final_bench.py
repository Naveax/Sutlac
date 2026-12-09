"""Fivefold: same-runner final independent comparison, no performance claims by CI success alone."""
import hashlib,json,math,os,pathlib,random,statistics,subprocess,sys,tempfile,time
OUT=pathlib.Path(__file__).resolve().parent
R=OUT.parent/'firin-native-v110'
sys.path.insert(0,str(R))
from fixtures import NAMES,fixture,words_for,sizes
from support import pack,run,digest,host
from goal import compare,aggregate
from v117_native import measure
from profile import PROFILE
P=R.parent/'firin-native-v116'
V109=R.parent/'firin-native-v109'
V99=R.parent/'firin-native-v99'
V89=R.parent/'firin-native-v89'
V80=R.parent/'firin-native-v79'
OLD=R.parent/'firin-native-v69'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def stats(v):
    s=sorted(v);m=statistics.median(s)
    return {'min':s[0],'median':m,'p95':s[math.ceil(.95*len(s))-1],'p99':s[math.ceil(.99*len(s))-1],'max':s[-1],'mad':statistics.median(abs(x-m) for x in s),'raw':v}
def compile_one(cmd,exe,env):
    exe.unlink(missing_ok=True);start=time.perf_counter_ns()
    subprocess.run(cmd,check=True,capture_output=True,timeout=120,env=env)
    return time.perf_counter_ns()-start
def resource_report(exe,data,expected,tag,p):
    # Separate launches: never contaminate the process wall timing.
    rss=[];path=p/(tag+'.rss')
    for _ in range(3):
        q=subprocess.run(['/usr/bin/time','-f','%M','-o',str(path),str(exe)],input=data,capture_output=True,timeout=15)
        assert q.returncode==0 and not q.stderr and q.stdout==expected,(tag,q)
        v=int(path.read_text().strip());rss.append(v if v>0 else None)
    return {'peak_rss_kib_samples':rss,'peak_rss_kib_median':statistics.median([v for v in rss if v is not None]) if any(v is not None for v in rss) else None}
def entry_frame(exe):
    raw=exe.read_bytes()
    assert raw[:4]==b'\x7fELF'
    if raw[176:179]==b'\x48\x81\xec':return int.from_bytes(raw[179:183],'little')
    return None
def static_stack(command,p,tag):
    # Compiler-reported per-function frame, not measured stack high-water.
    out=p/(tag+'.o');cmd=[*command[:-2],'-fstack-usage','-c','-o',str(out)]
    q=subprocess.run(cmd,capture_output=True,timeout=120)
    path=out.with_suffix('.su')
    if q.returncode or not path.exists():return None
    rows=[]
    for line in path.read_text().splitlines():
        parts=line.rsplit('\t',2)
        if len(parts)==3 and parts[1].isdigit():rows.append({'function':parts[0],'bytes':int(parts[1]),'kind':parts[2]})
    return rows or None
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(35035)
    versions={cc:subprocess.check_output([cc,'--version'],text=True).splitlines()[0] for cc in ('gcc','clang','g++','clang++','rustc')}
    reports={};checks=0
    shard=int(os.getenv('SHARD','0'));shards=int(os.getenv('SHARDS','1'))
    assert 0<=shard<shards
    cases=[(i,name) for i,name in enumerate(NAMES) if i%shards==shard]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);firin=p/'firin';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,P/'firin_v116.c','-o',firin],check=True)
        v109=p/'firin-v109';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,V109/'firin_v109.c','-o',v109],check=True)
        v99=p/'firin-v99';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,V99/'firin_v99.c','-o',v99],check=True)
        launcher=p/'launch';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,R/'launch.c','-o',launcher],check=True)
        prev=p/'firin-v89';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,V89/'firin_v89.c','-o',prev],check=True)
        legacy=p/'firin-v69';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,OLD/'firin_v69.c','-o',legacy],check=True)
        baseline=p/'firin-v79';subprocess.run([os.environ.get('CC','gcc'),*FLAGS,V80/'firin_v79.c','-o',baseline],check=True)
        identity={'v99_source_sha256':digest(V99/'firin_v99.c'),'v99_compiler_sha256':digest(v99),'launcher_sha256':digest(launcher),'v89_source_sha256':digest(V89/'firin_v89.c'),'v89_compiler_sha256':digest(prev),'v80_source_sha256':digest(V80/'firin_v79.c'),'v80_compiler_sha256':digest(baseline),'cpu_key_header_sha256':digest(R.parent/'firin-native-v88'/'cpu_key.h'),'compiler_sha256':digest(firin),'compiler_source_sha256':digest(P/'firin_v116.c'),'v109_source_sha256':digest(V109/'firin_v109.c'),'v109_compiler_sha256':digest(v109),'profile_sha256':digest(OUT/'profile.py'),'legacy_compiler_sha256':digest(legacy),'legacy_source_sha256':digest(OLD/'firin_v69.c'),'host':host()}
        for case,name in cases:
            rng=random.Random(35035+case)
            src=p/(name+'.stc');src.write_text(fixture(name))
            def words(n):return words_for(name,n,rng)
            tr,ho,fin=sizes(name)
            split={'train':[words(n) for n in tr],'holdout':[words(n) for n in ho]}
            final=[words(n) for n in fin]
            assert len({pack(x) for x in split['train']+split['holdout']+final})==12
            # Prespecified inputs only; no profile generation or execution.
            training_ns=0
            ref=p/(name+'-ref');subprocess.run([v109,src,'-o',ref,'--no-opt'],check=True)
            timed={};ordinary={};meta={};compile_commands={}
            env=dict(os.environ,CASE=str(case))
            variants=[('Firin default',firin,[]),('Firin auto',firin,PROFILE),('Firin V109',v109,['--auto-v109']),('Firin V99',v99,['--auto-v99']),('Firin V89',prev,['--auto-v89']),('Firin V80',baseline,['--auto-math']),('Firin no-opt',firin,['--no-opt']),('Firin V69',legacy,[])]
            if name.startswith('simd_'):
                variants.extend([('Firin scalar',firin,['--no-vector']),('Firin SSE2',firin,['--sse2']),('Firin AVX2',firin,['--avx2'])])
            for label,compiler,flags in variants:
                ex=p/(name+label.replace(' ','_')+'-raw');out=p/(name+label.replace(' ','_')+'-ordinary')
                base=[compiler,src,'-o'];tc=[*base,ex,'--bench-kernel',*flags];oc=[*base,out,*flags]
                compile_one(tc,ex,env);compile_commands[label]=oc
                timed[label]=ex;ordinary[label]=out
            for cc in ('gcc','clang','g++','clang++','rustc'):
                ex=p/(name+cc+'-raw');out=p/(name+cc+'-ordinary')
                if cc=='rustc':
                    base=[cc,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',R/'reference.rs']
                    tc=[*base,'-o',ex];oc=[*base,'--cfg','ordinary','-o',out]
                else:
                    base=[cc,'-O3','-march=native','-x','c++' if '++' in cc else 'c','-std=c++20' if '++' in cc else '-std=c17',f'-DCASE={case}',R/'reference.c']
                    tc=[*base,'-o',ex];oc=[*base,'-DORDINARY','-o',out]
                compile_one(tc,ex,env);compile_commands[cc]=oc
                timed[cc]=ex;ordinary[cc]=out
            compile_times={k:[] for k in compile_commands}
            crng=random.Random(100000+case)
            for _ in range(5):
                order=list(compile_commands);crng.shuffle(order)
                for k in order:compile_times[k].append(compile_one(compile_commands[k],ordinary[k],env))
            for k,oc in compile_commands.items():
                out=ordinary[k];meta[k]={'compile_ns':stats(compile_times[k]),'bytes':out.stat().st_size,'sha256':digest(out),'command':[str(x) for x in oc]}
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
                result={k:{'body_ns':stats(body[k]),'process_ns':stats(process[k])} for k in timing_labels}
                for k,values in measure(launcher,ordinary,data,p).items():result[k]['native_process_ns']=stats(values)
                return result,expected
            # Prespecified independent final input sizes; no retuning.
            primary,expected=sample(final[-2])
            by_size={str(final[-2][0]):{'input':final[-2],'checksum':expected.hex(),'results':primary,'goal':compare(primary)}}
            if name!='empty':
                for words0 in (final[-3],final[-1]):
                    samples,checksum=sample(words0)
                    by_size[str(words0[0])]={'input':words0,'checksum':checksum.hex(),'results':samples,'goal':compare(samples)}
            result={k:{**meta[k],**primary[k]} for k in timing_labels}
            result['Firin no-opt']=meta['Firin no-opt']
            for label in result:
                if label=='Firin no-opt':continue
                tag=name+'-'+label.replace(' ','_')
                result[label]['resources']=resource_report(ordinary[label],pack(final[-2]),expected,tag,p)
                if label.startswith('Firin'):
                    result[label]['resources']['entry_frame_bytes']=entry_frame(ordinary[label])
                elif label!='rustc':
                    result[label]['resources']['compiler_stack_usage']=static_stack(meta[label]['command'],p,tag)
                else:result[label]['resources']['compiler_stack_usage']=None
            best=min(result[k]['body_ns']['median'] for k in ('gcc','clang','g++','clang++','rustc'))
            default=result['Firin default']['body_ns']['median'];tuned=result['Firin auto']['body_ns']['median']
            old=result['Firin V69']['body_ns']['median']
            ratio=tuned/max(1,best);guard=all(v['results']['Firin auto']['body_ns']['median']<=min(v['results'][k]['body_ns']['median'] for k in ('Firin default','Firin V109'))*1.05+50 for v in by_size.values())
            row={'profile':'v130-predeclared','flags':PROFILE,'training_ns':0,'training_timed_launches':0,'unique_profiles':0,'final_inputs':final,'timed_input':final[-2],'checksum':expected.hex(),'rival_best_ns':best,'v69_ns':old,'tuned_vs_v69_ratio':tuned/max(1,old),'tuned_vs_best_ratio':ratio,'tuned_regression_guard':guard,'parity_within_5pct':ratio<=1.05,'results':result,'size_results':by_size,'fivefold':compare(result,include_compile=True),'cold_compile_ns':training_ns+result['Firin auto']['compile_ns']['median'],'cold_compile_speedup':min(result[k]['compile_ns']['median'] for k in ('gcc','clang','g++','clang++','rustc'))/(training_ns+result['Firin auto']['compile_ns']['median'])}
            row['v80_guard_by_size']={k:v['results']['Firin auto']['body_ns']['median']<=v['results']['Firin V80']['body_ns']['median']*1.05+50 for k,v in by_size.items()}
            row['v89_guard_by_size']={k:v['results']['Firin auto']['body_ns']['median']<=v['results']['Firin V89']['body_ns']['median']*1.05+50 for k,v in by_size.items()}
            row['v99_guard_by_size']={k:v['results']['Firin auto']['body_ns']['median']<=v['results']['Firin V99']['body_ns']['median']*1.05+50 for k,v in by_size.items()}
            reports[name]=row
            print('FINAL_CASE '+json.dumps({'name':name,'profile':row['profile'],'default_ns':default,'tuned_ns':tuned,'v69_ns':old,'rival_best_ns':best,'parity':row['parity_within_5pct'],'guard':guard,'fivefold':row['fivefold'],'cold_compile_speedup':row['cold_compile_speedup'],'training_ns':training_ns,'size_goals':{k:v['goal'] for k,v in by_size.items()}}),flush=True)
    # Empty is calibration, not a performance workload.
    assert checks==156*len(cases)+36*sum(name.startswith('simd_') for _,name in cases),(checks,len(reports))
    work=[v for k,v in reports.items() if k!='empty']
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'shard':shard,'shards':shards,**identity,'versions':versions,'source_hashes':{x.name:digest(x) for x in (R/'reference.c',R/'reference.rs',R/'fixtures.py',R/'final_bench.py',R/'support.py',R/'goal.py',R/'launch.c',R/'native_launch.py')},'preacceptance_source_hashes':{x.name:digest(x) for x in (OUT/'final_bench.py',OUT/'profile.py',OUT/'v117_native.py')},'checks':checks,'candidate_builds':0,'external_profile_training_ns':0,'body_samples':101,'process_samples':31,'native_process_samples':101,'compile_samples':5,'resource_samples':3,'workloads':len(work),'parity_count':sum(v['parity_within_5pct'] for v in work),'auto_guard_count':sum(v['tuned_regression_guard'] for v in work),'v69_within_5pct_count':sum(v['tuned_vs_v69_ratio']<=1.05 for v in work),'legacy_parity_gate':'PASS' if all(v['parity_within_5pct'] and v['tuned_regression_guard'] for v in work) else 'NO-GO','method':'V130 predeclared explicit candidate, V110 frozen V100 130 cases, actual V109 and V99 comparison and native posix_spawn+waitpid (regular file stdin, /dev/null stdout) measured separately; each case same pinned runner, prespecified independent inputs, no training; CLOCK_MONOTONIC_RAW body incl overhead, ordinary process wall incl launch and I/O, compile wall incl compiler launch, randomized order, no subtraction; C/C++/Rust use hand-equivalent closed forms, wrapper/call overhead differs; parity threshold is within 5% of fastest rival median; not a universal language ranking','fivefold_goal':aggregate(reports),'cases':reports}
    native_rows=[v['goal']['native_process_ns'] for k,w in reports.items() if k!='empty' for v in w['size_results'].values()]
    report['native_process_gate']='PASS' if all(v['pass'] for v in native_rows) else 'NO-GO'
    report['performance_gate']='PASS' if report['fivefold_goal']['runtime_gate']=='PASS' and report['native_process_gate']=='PASS' and report['fivefold_goal']['compile_gate']=='PASS' else 'NO-GO'
    (OUT/'final_report.json').write_text(json.dumps(report,indent=2))
    print('V130_SHARD '+json.dumps({k:v for k,v in report.items() if k!='cases'}),flush=True)
if __name__=='__main__':main()

"""Full training versus racing, identical corpus, independent final inputs."""
import json,os,pathlib,random,statistics,subprocess,tempfile,time
from profile_select import train,apply,build,run,digest,host,pack
from fixtures import fixture,words_for
R=pathlib.Path(__file__).resolve().parent
P=R.parent/'firin-native-v56'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(57057);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin'
        subprocess.run([os.environ.get('CC','gcc'),*FLAGS,P/'firin_v56.c','-o',compiler],check=True)
        for name in ('register','array_state','scheduled','dep4','super45','reuse8'):
            src=p/(name+'.stc');src.write_text(fixture(name))
            split={'train':[words_for(name,n,rng) for n in (257,4096,12000)],'holdout':[words_for(name,n,rng) for n in (17,7001,16000)]}
            final=[words_for(name,n,rng) for n in (127,20000,32749)]
            assert len({pack(x) for x in split['train']+split['holdout']+final})==9
            corpus=p/(name+'.json');corpus.write_text(json.dumps(split))
            order=['race','exhaustive'];rng.shuffle(order)
            evidence={};bins={};ordinary={}
            for strategy in order:
                profile=R/(name+'_'+strategy+'_profile.json')
                start=time.perf_counter_ns();o=train(compiler,src,corpus,profile,15,31,strategy);elapsed=time.perf_counter_ns()-start
                ex=p/(name+'_'+strategy);apply(compiler,src,profile,ex);ordinary[strategy]=ex
                timed=p/(name+'_'+strategy+'_timed');build(compiler,src,timed,('--bench-kernel',*o['approved_flags']));bins[strategy]=timed
                evidence[strategy]={'training_ns':elapsed,'unique':o['unique_timed_binaries'],'launches':o['training_timed_launches'],'full_launches':o['exhaustive_timed_launches'],'finalists':len(o['finalists']),'approved':o['approved_mode'],'holdout_guard':o['holdout_guard_pass']}
            default=p/(name+'_default');build(compiler,src,default,('--bench-kernel',));bins['default']=default
            ref=p/(name+'_ref');build(compiler,src,ref,('--no-opt',))
            measured=[]
            for words in final:
                data=pack(words);expected=run(ref,data,False)
                for ex in ordinary.values():assert run(ex,data,False)==expected
                samples={x:[] for x in bins}
                for i in range(54):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        val=run(bins[label],data,True,expected)
                        if i>=3:samples[label].append(val)
                med={k:statistics.median(v) for k,v in samples.items()}
                measured.append({'input':words,'medians_ns':med,'race_guard_vs_full':med['race']<=med['exhaustive']*1.05+50,'race_guard_vs_default':med['race']<=med['default']*1.05+50,'raw_ns':samples})
            assert evidence['race']['unique']==evidence['exhaustive']['unique']
            rows.append({'case':name,'evidence':evidence,'final':measured,'training_speedup':evidence['exhaustive']['training_ns']/evidence['race']['training_ns']})
    report={'head':os.environ.get('EXPECTED','local'),'bootstrap':os.environ.get('CC','gcc'),'host':host(),'source_sha256':digest(P/'firin_v56.c'),'rows':rows,'all_final_guards':all(y['race_guard_vs_full'] and y['race_guard_vs_default'] for x in rows for y in x['final'])}
    (R/'race_report.json').write_text(json.dumps(report,indent=2))
    print('V57_REPORT '+json.dumps({**report,'rows':[{**x,'final':[{k:v for k,v in y.items() if k!='raw_ns'} for y in x['final']]} for x in rows]}))
if __name__=='__main__':main()

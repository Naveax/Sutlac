"""Host/source-bound measured thresholds; never train on final inputs."""
import json,os,pathlib,random,subprocess,tempfile
from profile_select import MODES,train,apply,pack,run,build,measure,host,digest
R=pathlib.Path(__file__).resolve().parent
SRC='let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=0\nlet t=0\nlet s=0\nwhile i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\nwrite64 s\nexit 0\n'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(44044)
    def inputs(ns):return [[n,*[rng.getrandbits(64) for _ in range(4)]] for n in ns]
    tr=inputs([1,7,15,31,63,127,257,4096,20000])
    ho=inputs([3,9,17,33,65,129,513,7001,16000])
    final=inputs([0,2,8,16,32,64,128,256,1024,32749])
    assert len({pack(x) for x in tr+ho+final})==len(tr+ho+final)
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';src=p/'test.stc';corpus=p/'corpus.json'
        subprocess.run([os.getenv('CC','gcc'),*FLAGS,R/'firin_v44.c','-o',compiler],check=True)
        src.write_text(SRC);corpus.write_text(json.dumps({'train':tr,'holdout':ho}))
        profile=R/'simd_profile.json'
        report=train(compiler,src,corpus,profile,15,31)
        approved=p/'approved';apply(compiler,src,profile,approved)
        ref=p/'ref';build(compiler,src,ref,('--no-opt',))
        data=[pack(x) for x in final];truth=[run(ref,x,False) for x in data]
        for x,y in zip(data,truth):assert run(approved,x,False)==y
        bins={}
        for label,flags in [('default',()),('selected',tuple(report['approved_flags'])),('scalar',MODES['scalar']),('sse2',MODES['sse2']),('avx2',MODES['avx2'])]:
            exe=p/label;build(compiler,src,exe,('--bench-kernel',*flags));bins[label]=exe
        rows=measure(bins,data,truth,101,44045)
        final_guard=all(r['median_ns']['selected']<=r['median_ns']['default']*1.05+50 for r in rows)
        result={'head':os.getenv('EXPECTED','local'),'host':host(),'compiler_source_sha256':digest(R/'firin_v44.c'),'modes':len(MODES),'unique_binaries':len(set(report['timed_binary_sha256'].values())),'selected':report['selected_before_holdout'],'approved':report['approved_mode'],'holdout_pass':report['holdout_guard_pass'],'final_guard_pass':final_guard,'final_ordinary_checks':len(final),'final_sizes':[x[0] for x in final],'final_rows':rows}
        (R/'simd_report.json').write_text(json.dumps(result,indent=2))
        print('SIMD_REPORT '+json.dumps({**{k:v for k,v in result.items() if k!='final_rows'},'medians':[r['median_ns'] for r in rows]}),flush=True)
if __name__=='__main__':main()

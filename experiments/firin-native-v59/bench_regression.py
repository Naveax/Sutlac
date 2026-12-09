"""Paired same-host regressions, compare cold fix, prior layout, and pre-pass baseline."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v59 import build,MASK,test_v54,test_v55
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(59060)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def evaluate(kind,source,fixtures,baseline):
            src.write_text(source);bins={}
            for label,flags in [('fixed',[]),('prior',['--no-regression-fix']),('baseline',[baseline])]:
                ex=p/label;ex.unlink(missing_ok=True)
                subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],check=True);bins[label]=ex
            for meta,data,expected in fixtures:
                samples={x:[] for x in bins}
                for i in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=10)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(kind,meta,label,q)
                        if i>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={k:statistics.median(v) for k,v in samples.items()}
                rows.append({'kind':kind,**meta,'median_ns':med,'raw_ns':samples,'vs_prior_guard':med['fixed']<=med['prior']*1.05+50,'vs_baseline_guard':med['fixed']<=med['baseline']*1.05+50})
        fixtures=[]
        for stride in (22,0x9e3779b97f4a7c15,MASK-2):
            for count in (127,20000,32749,1048575,1048576,4194304,16777216):
                a,b,c=[rng.getrandbits(64) for _ in range(3)];d=(stride-b)&MASK
                data=struct.pack('<8Q',count,a,b,c,d,0,0,0)
                expected=struct.pack('<Q',test_v54.xor_sum(count,(a*b+c*d)&MASK,stride))
                fixtures.append(({'stride':str(stride),'count':count},data,expected))
        evaluate('floor',test_v54.BASE+test_v54.BODY+'write64 s\nexit 0\n',fixtures,'--no-pair-floor')
        for m in (45,1099511628211):
            fixtures=[]
            for key in (0,13,1<<63):
                for count in (127,128,20000,32749):
                    data=struct.pack('<3Q',count,7,key);expected=struct.pack('<Q',test_v55.scalar(7,key,m,count))
                    fixtures.append(({'multiplier':str(m),'key':str(key),'count':count},data,expected))
            source=f'array a[16]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset a[k]=v\nwhile i<n\nset t=(t^a[k])*{m}\nset i=i+1\nend\nwrite64 t\nexit 0\n'
            evaluate('hash',source,fixtures,'--no-hash-loop')
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['vs_prior_guard'] and x['vs_baseline_guard'] for x in rows)}
    (R/'regression_report.json').write_text(json.dumps(report,indent=2))
    print('V59_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

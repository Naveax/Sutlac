"""Same-host comparisons across runtime range domains, raw medians."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v74 import BASE,body,build,oracle,classify,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(74075);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        src.write_text(BASE+body()+'write64 t\nexit 0\n')
        bins={};sizes={}
        for label,flags in [('legacy',[]),('runtime',['--runtime-rem']),('range',['--range-rem'])]:
            ex=p/label
            q=subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
            assert q.returncode==0,q.stderr
            bins[label]=ex;sizes[label]=ex.stat().st_size
        for width in (8,16,32,64):
            half=(1<<(width-1))-1
            for m in (3,7,10,half):
                for count in ((0,1,31,127) if width==8 else (0,1,127,20000,32749)):
                    n=half;i=n-count;t=half;k=rng.randrange(half+1)
                    assert classify(n,t,k,m)==width
                    data=struct.pack('<5Q',n,i,t,k,m);status,result,_=oracle(n,i,t,k,m)
                    assert status==0
                    expected=struct.pack('<Q',result);samples={x:[] for x in bins}
                    for j in range(105):
                        order=list(bins);rng.shuffle(order)
                        for label in order:
                            q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                            assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(width,m,count,label,q)
                            if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                    med={x:statistics.median(v) for x,v in samples.items()}
                    rows.append({'width':width,'divisor':str(m),'count':count,'median_ns':med,'bytes':sizes,'raw_ns':samples,'guard':med['range']<=med['runtime']*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'range_report.json').write_text(json.dumps(report,indent=2))
    print('V74_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

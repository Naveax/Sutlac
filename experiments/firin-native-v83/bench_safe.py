"""V83 original regression workloads and stable virtual memory timing."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v83 import build,fixture,oracle,words
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(83084);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for kind,count in [('seq',32),('seq',128),('mutation',32),('mutation',128),('dag',32),('dag',128),('simd',2048),('simd',4096),('memory',8),('memory',32),('memory',128)]:
            src.write_text(fixture(kind,count));bins={};sizes={};stats={};compile_ns={}
            modes=[('legacy',[]),('auto',['--auto-math']),('safe',['--auto-safe','--auto-safe-stats'])]
            if kind=='memory':modes.extend([('virtual',['--ssa-virtual']),('stable',['--virtual-stable','--virtual-stable-stats'])])
            for label,flags in modes:
                ex=p/label;times=[]
                for j in range(6):
                    ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                    q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True);elapsed=time.perf_counter_ns()-start
                    assert q.returncode==0,q.stderr
                    if j:times.append(elapsed)
                sizes[label]=ex.stat().st_size;compile_ns[label]=times
                ex.unlink();q=subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                assert q.returncode==0,q.stderr;bins[label]=ex;stats[label]=q.stderr.decode().strip()
            for i in range(2 if kind=='memory' else 1):
                v=words(kind,count,rng,i)
                if kind=='memory':v[1]=3;v[2]=3 if i else 7
                if kind=='simd':v[0]=count
                data=struct.pack('<'+'Q'*len(v),*v);expected=struct.pack('<Q',oracle(kind,count,v));samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(kind,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                guard=med['safe']<=med['legacy']*1.05+50
                stable_guard=kind!='memory' or med['stable']<=med['virtual']*1.05+50
                rows.append({'kind':kind,'count':count,'alias':bool(i) if kind=='memory' else None,'median_ns':med,'bytes':sizes,'compile_ns':compile_ns,'stats':stats,'raw_ns':samples,'guard':guard,'stable_guard':stable_guard})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] and x['stable_guard'] for x in rows)}
    (R/'safe_report.json').write_text(json.dumps(report,indent=2))
    print('V83_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

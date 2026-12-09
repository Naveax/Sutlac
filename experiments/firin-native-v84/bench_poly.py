"""V84 polynomial synthesis timings on original mutation and additional blocks."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v84 import build,fixture,oracle
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(84085);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for kind in ('mutation','linear','quadratic','cancel','wrap','affine'):
            for count in (8,32,128):
                src.write_text(fixture(kind,count));bins={};sizes={};stats={};compile_ns={}
                for label,flags in [('legacy',[]),('auto',['--auto-math']),('safe',['--auto-safe']),('poly',['--poly-block','--poly-stats'])]:
                    ex=p/label;times=[]
                    for j in range(6):
                        ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                        q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True);elapsed=time.perf_counter_ns()-start
                        assert q.returncode==0,q.stderr
                        if j:times.append(elapsed)
                    sizes[label]=ex.stat().st_size;compile_ns[label]=times
                    ex.unlink();q=subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                    assert q.returncode==0,q.stderr;bins[label]=ex;stats[label]=q.stderr.decode().strip()
                n,a,b=[rng.getrandbits(64) for _ in range(3)]
                data=struct.pack('<3Q',n,a,b);expected=struct.pack('<Q',oracle(kind,count,n,a,b));samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(kind,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'kind':kind,'count':count,'median_ns':med,'bytes':sizes,'compile_ns':compile_ns,'stats':stats,'raw_ns':samples,'guard':med['poly']<=med['legacy']*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'poly_report.json').write_text(json.dumps(report,indent=2))
    print('V84_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

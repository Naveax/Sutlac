"""Paired same-host legacy/SSA array/forwarded array benchmark."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v66 import build,BASE,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(66067);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for repeat in (1,8,32,128):
            for alias in (False,True):
                body=('set t=t+a[k]+a[k]\n'+('set a[l]=w\n' if alias else 'set b[l]=w\n'))*repeat
                src.write_text(BASE+'set a[k]=v\n'+body+'write64 t\nexit 0\n')
                bins={};sizes={};stats={}
                for label,opts in [('legacy',[]),('ssa',['--ssa-memory','--no-ssa-forward']),('forward',['--ssa-memory','--ssa-memory-stats'])]:
                    for timed in (False,True):
                        ex=p/(label+str(timed));ex.unlink(missing_ok=True)
                        q=subprocess.run([c,src,'-o',ex,*opts,*(['--bench-kernel'] if timed else [])],capture_output=True)
                        assert q.returncode==0,(q.stderr,src.read_text())
                        bins[label,timed]=ex
                        if not timed:sizes[label]=ex.stat().st_size;stats[label]=q.stderr.decode().strip()
                v,w=rng.getrandbits(64),rng.getrandbits(64);data=struct.pack('<4Q',3,3,v,w)
                expected=struct.pack('<Q',(2*v+2*(repeat-1)*(w if alias else v))&MASK)
                samples={str(key):[] for key in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for key in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[key]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                        assert q.returncode==0 and not q.stderr and q.stdout[:8]==expected and len(q.stdout)==(16 if key[1] else 8)
                        if j>=4:samples[str(key)].append(struct.unpack_from('<Q',q.stdout,8)[0] if key[1] else elapsed)
                med={k:statistics.median(v) for k,v in samples.items()}
                rows.append({'repeat':repeat,'alias':alias,'bytes':sizes,'stats':stats,'median_ns':med,'raw_ns':samples,'guard':med["('forward', True)"]<=med["('ssa', True)"]*1.05+50})
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'memory_report.json').write_text(json.dumps(report,indent=2))
    print('V66_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

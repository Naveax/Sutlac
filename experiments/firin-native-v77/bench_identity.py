"""Paired identity timing and machine code size, exact oracle."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v77 import build,fixture,oracle,CASES
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(77078);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for kind,expr,calc in CASES:
            for count in (8,32,128):
                src.write_text(fixture(expr,count));bins={};sizes={};stats={}
                for label,flags in [('legacy',[]),('reuse',['--ssa-reuse']),('identity',['--ssa-identity','--ssa-identity-stats']),('scheduled',['--ssa-identity','--ssa-identity-stats','--ssa-schedule'])]:
                    for timed in (False,True):
                        ex=p/(label+str(timed));ex.unlink(missing_ok=True)
                        q=subprocess.run([compiler,src,'-o',ex,*flags,*(['--bench-kernel'] if timed else [])],capture_output=True)
                        assert q.returncode==0,q.stderr
                        bins[label,timed]=ex
                        if timed:stats[label]=q.stderr.decode().strip()
                        else:sizes[label]=ex.stat().st_size
                a,b,c=[rng.getrandbits(64) for _ in range(3)]
                data=struct.pack('<3Q',a,b,c);expected=struct.pack('<Q',oracle(calc,count,a,b,c));samples={str(x):[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for key in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[key]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                        assert q.returncode==0 and not q.stderr and q.stdout[:8]==expected and len(q.stdout)==(16 if key[1] else 8),(kind,count,key,q)
                        if j>=4:samples[str(key)].append(struct.unpack_from('<Q',q.stdout,8)[0] if key[1] else elapsed)
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'kind':kind,'count':count,'median_ns':med,'bytes':sizes,'stats':stats,'raw_ns':samples,'guard':med["('identity', True)"]<=med["('reuse', True)"]*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'identity_report.json').write_text(json.dumps(report,indent=2))
    print('V77_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

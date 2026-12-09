"""Paired ordinary process and raw body measurements for physical SSA."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v64 import build,fixture,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(64065);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for n,depth in ((1,3),(3,7),(5,15),(8,31)):
            source,_=fixture(n,depth);src.write_text(source)
            bins={};sizes={}
            for label,flags in [('legacy',[]),('ssa',['--ssa-native'])]:
                for timed in (False,True):
                    ex=p/(label+str(timed));ex.unlink(missing_ok=True)
                    subprocess.run([c,src,'-o',ex,*flags,*(['--bench-kernel'] if timed else [])],check=True)
                    bins[label,timed]=ex
                    if not timed:sizes[label]=ex.stat().st_size
            values=[rng.getrandbits(64) for _ in range(n)];data=struct.pack('<'+'Q'*n,*values)
            expected=struct.pack('<Q',(values[-1]+sum(values[j%n] for j in range(depth)))&MASK)
            samples={str(key):[] for key in bins}
            for j in range(105):
                order=list(bins);rng.shuffle(order)
                for key in order:
                    start=time.perf_counter_ns();q=subprocess.run([bins[key]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                    assert q.returncode==0 and not q.stderr and q.stdout[:8]==expected and len(q.stdout)==(16 if key[1] else 8)
                    if j>=4:samples[str(key)].append(struct.unpack_from('<Q',q.stdout,8)[0] if key[1] else elapsed)
            rows.append({'locals':n,'depth':depth,'bytes':sizes,'median_ns':{k:statistics.median(v) for k,v in samples.items()},'raw_ns':samples})
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':101,'rows':rows}
    (R/'ssa_native_report.json').write_text(json.dumps(report,indent=2))
    print('V64_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

"""Same-host V64 vs scheduled SSA, pure DAGs and pressure cases."""
import json,os,pathlib,random,re,statistics,struct,subprocess,tempfile,time
from test_v65 import build,fixture,tree,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(65066)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for depth in (3,4,5,6):
            expr,calc=tree(rng,depth)
            # Repeat enough arithmetic to make body timing meaningful, odd count.
            for repeat in (1,31):
                src.write_text(fixture(expr,repeat));bins={};sizes={};schedule=''
                for label,opts in [('legacy',[]),('ssa',['--ssa-native']),('scheduled',['--ssa-schedule','--ssa-schedule-stats'])]:
                    for timed in (False,True):
                        ex=p/(label+str(timed));ex.unlink(missing_ok=True)
                        q=subprocess.run([c,src,'-o',ex,*opts,*(['--bench-kernel'] if timed else [])],capture_output=True)
                        assert q.returncode==0,(q.stderr,src.read_text())
                        if label=='scheduled' and timed:schedule=q.stderr.decode().strip()
                        bins[label,timed]=ex
                        if not timed:sizes[label]=ex.stat().st_size
                values={x:rng.getrandbits(64) for x in 'abcdefgh'}
                data=struct.pack('<8Q',*values.values());expected=struct.pack('<Q',calc(values))
                samples={str(key):[] for key in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for key in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[key]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                        assert q.returncode==0 and not q.stderr and q.stdout[:8]==expected and len(q.stdout)==(16 if key[1] else 8)
                        if j>=4:samples[str(key)].append(struct.unpack_from('<Q',q.stdout,8)[0] if key[1] else elapsed)
                med={k:statistics.median(v) for k,v in samples.items()}
                rows.append({'depth':depth,'repeat':repeat,'bytes':sizes,'schedule':schedule,'median_ns':med,'raw_ns':samples,'guard':med["('scheduled', True)"]<=med["('ssa', True)"]*1.05+50})
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'schedule_report.json').write_text(json.dumps(report,indent=2))
    print('V65_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

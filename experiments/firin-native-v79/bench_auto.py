"""V79 raw body timing and compile overhead; host policy vs explicit baseline."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v79 import build,fixtures,inputs,parse
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(79080);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for name,source,mem,argc,oracle in fixtures():
            src.write_text(source);bins={};sizes={};compile_ns={};selected={}
            modes=[('legacy',[]),('auto',['--auto-math','--auto-math-stats']),('generic',['--auto-math','--auto-target=generic','--auto-math-stats']),('full_cost',['--ssa-cost=generic']+(['--ssa-memory'] if mem else []))]
            for label,flags in modes:
                ex=p/label;times=[]
                for j in range(6):
                    ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                    q=subprocess.run([c,src,'-o',ex,*flags],capture_output=True);elapsed=time.perf_counter_ns()-start
                    assert q.returncode==0,(name,label,q.stderr)
                    if j:times.append(elapsed)
                sizes[label]=ex.stat().st_size;compile_ns[label]=times
                ex.unlink()
                q=subprocess.run([c,src,'-o',ex,*flags,'--bench-kernel'],capture_output=True)
                assert q.returncode==0,(name,label,q.stderr)
                if label in ('auto','generic'):selected[label]=parse(q.stderr)
                bins[label]=ex
            v=inputs(name,mem,argc,rng);data=struct.pack('<'+'Q'*argc,*v);expected=struct.pack('<Q',oracle(v));samples={x:[] for x in bins}
            for j in range(105):
                order=list(bins);rng.shuffle(order)
                for label in order:
                    q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                    assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(name,label,q)
                    if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
            med={x:statistics.median(v) for x,v in samples.items()}
            rows.append({'name':name,'median_ns':med,'bytes':sizes,'compile_ns':compile_ns,'selected':selected,'raw_ns':samples,'guard':med['auto']<=med['legacy']*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'vendor':next(x.split(':',1)[1].strip() for x in info if x.startswith('vendor_id')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'auto_report.json').write_text(json.dumps(report,indent=2))
    print('V79_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

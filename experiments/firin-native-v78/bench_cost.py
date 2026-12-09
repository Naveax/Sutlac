"""Explicit cost hypotheses versus native SSA variants on the same host."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v78 import build,fixtures,parse,TARGETS
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(78079);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for name,source,mem,argc,oracle in fixtures():
            src.write_text(source);bins={};sizes={};compile_ns={};selected={}
            base=['--ssa-memory'] if mem else []
            modes=[('native',['--ssa-native']),('reuse',['--ssa-reuse']),('identity',['--ssa-identity'])]+[(target,['--ssa-cost='+target,'--ssa-cost-stats']) for target in TARGETS]
            for label,flags in modes:
                ex=p/label;times=[]
                for j in range(6):
                    ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                    q=subprocess.run([c,src,'-o',ex,*base,*flags],capture_output=True)
                    elapsed=time.perf_counter_ns()-start;assert q.returncode==0,q.stderr
                    if j:times.append(elapsed)
                sizes[label]=ex.stat().st_size;compile_ns[label]=times
                if label in TARGETS:parse(q.stderr,label)
                ex.unlink()
                q=subprocess.run([c,src,'-o',ex,*base,*flags,'--bench-kernel'],capture_output=True)
                assert q.returncode==0,q.stderr
                if label in TARGETS:selected[label]=parse(q.stderr,label)
                bins[label]=ex
            v=[rng.getrandbits(64) for _ in range(argc)]
            if mem:v[0]%=16;v[1]=v[0] if name.endswith('32') else v[1]%16
            data=struct.pack('<'+'Q'*argc,*v);expected=struct.pack('<Q',oracle(v));samples={x:[] for x in bins}
            for j in range(105):
                order=list(bins);rng.shuffle(order)
                for label in order:
                    q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                    assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(name,label,q)
                    if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
            med={x:statistics.median(v) for x,v in samples.items()}
            rows.append({'name':name,'median_ns':med,'bytes':sizes,'compile_ns':compile_ns,'selected':selected,'raw_ns':samples,'guards':{t:med[t]<=med['native']*1.05+50 for t in TARGETS}})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'vendor':next(x.split(':',1)[1].strip() for x in info if x.startswith('vendor_id')),'samples':101,'rows':rows,'all_guards':all(all(x['guards'].values()) for x in rows)}
    (R/'cost_report.json').write_text(json.dumps(report,indent=2))
    print('V78_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

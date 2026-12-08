"""Uninstrumented end-to-end process timings; no timer subtraction."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v86 import build,fixtures,parse
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(86087);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for name,source,v,expected,status in fixtures():
            src.write_text(source);bins={};sizes={};stats={};compile_ns={}
            for label,flags in [('legacy',[]),('micro',['--micro-start','--micro-stats'])]:
                ex=p/label;times=[]
                for j in range(11):
                    ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                    q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
                    elapsed=time.perf_counter_ns()-start
                    assert q.returncode==0,q.stderr
                    if j:times.append(elapsed)
                bins[label]=ex;sizes[label]=ex.stat().st_size;compile_ns[label]=times
                if label=='micro':stats=parse(q.stderr)
            data=struct.pack('<'+'Q'*len(v),*v);samples={x:[] for x in bins}
            for j in range(211):
                order=list(bins);rng.shuffle(order)
                for label in order:
                    start=time.perf_counter_ns();q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                    elapsed=time.perf_counter_ns()-start
                    assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(name,label,q)
                    if j>=10:samples[label].append(elapsed)
            med={x:statistics.median(v) for x,v in samples.items()}
            rows.append({'name':name,'median_process_ns':med,'bytes':sizes,'stats':stats,'compile_ns':compile_ns,'raw_process_ns':samples,'guard':med['micro']<=med['legacy']*1.05+50000})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':201,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'micro_report.json').write_text(json.dumps(report,indent=2))
    print('V86_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_process_ns'} for x in rows]}))
if __name__=='__main__':main()

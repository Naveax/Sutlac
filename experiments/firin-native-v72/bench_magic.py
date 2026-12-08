"""Same-host exact magic vs prior reciprocal vs hardware remainder path."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v72 import build,loop,oracle,plan
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(72073);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for m in (1,2,3,4,5,6,7,8,9,10,11,13,31,63,257,65537):
            src.write_text(loop(m));bins={};sizes={}
            for label,flags in [('legacy',[]),('magic',['--magic-rem']),('div',['--no-strength'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                assert q.returncode==0,q.stderr
                bins[label]=ex;sizes[label]=ex.stat().st_size
            for count in (127,20000,32749):
                a=rng.getrandbits(64);data=struct.pack('<QQ',count,a);expected=struct.pack('<Q',oracle(count,a,m))
                samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(m,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'divisor':m,'count':count,'eligible':plan(m) is not None,'median_ns':med,'bytes':sizes,'raw_ns':samples,'guard':med['magic']<=med['legacy']*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'magic_report.json').write_text(json.dumps(report,indent=2))
    print('V72_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

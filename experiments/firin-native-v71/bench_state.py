"""Small-number loop elimination: paired benchmark, raw body and code size."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v71 import build,source,oracle,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(71072);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for op,k,m in (('+',9,10),('-',7,9),('*',7,10),('*',6,8),('*',3,7),('^',7,9),('*',0,10),('*',10,1)):
            src.write_text(source(op,k,m).replace('write64 t\nwrite64 i\nwrite64 n\n','write64 t\n'))
            bins={};sizes={}
            for label,flags in [('legacy',[]),('small_state',['--small-state'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                assert q.returncode==0,q.stderr
                bins[label]=ex;sizes[label]=ex.stat().st_size
            for count in (0,1,7,127,20000,1048576):
                t=rng.getrandbits(64);data=struct.pack('<3Q',count,0,t);expected=struct.pack('<Q',oracle(t,op,k,m,count))
                samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(op,k,m,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'op':op,'k':k,'m':m,'count':count,'median_ns':med,'bytes':sizes,'raw_ns':samples,'guard':med['small_state']<=med['legacy']*1.05+50,'speedup':med['legacy']/max(1,med['small_state'])})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'small_state_report.json').write_text(json.dumps(report,indent=2))
    print('V71_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

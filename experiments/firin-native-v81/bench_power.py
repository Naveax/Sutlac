"""Same-host affine loop elimination, raw body timing; full-width oracle."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v81 import build,BASE,CASES,power,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(81082);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for name,expr,a,b in CASES:
            src.write_text(BASE+'while i<n\nset t='+expr+'\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            bins={};sizes={}
            for label,flags in [('auto',['--auto-math']),('power',['--auto-math','--affine-power'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                assert q.returncode==0,q.stderr;bins[label]=ex;sizes[label]=ex.stat().st_size
            for count in (0,1,7,63,64,127,20000,1048576,MASK):
                t,k=rng.getrandbits(64),rng.getrandbits(64);data=struct.pack('<4Q',count,0,t,k)
                expected=struct.pack('<Q',power(count,t,a,b))
                labels=list(bins) if count!=MASK else ['power']
                samples={x:[] for x in labels}
                for j in range(105):
                    order=labels[:];rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(name,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'name':name,'count':str(count),'median_ns':med,'bytes':sizes,'raw_ns':samples,'guard':('auto' not in med or med['power']<=med['auto']*1.05+50)})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'power_report.json').write_text(json.dumps(report,indent=2))
    print('V81_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

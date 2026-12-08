"""Paired raw body timing; no overhead subtraction, exact result checks."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v68 import build,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(68069);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for op in '+^':
            src.write_text(f'array a[4096]\nlet n=input64\nlet i=input64\nlet x=input64\nlet t=7\nset a[0]=x\nset a[31]=x+1\nset a[4095]=x-1\nwhile i<n\nset t=t{op}a[i]\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            bins={}
            for label,opts in [('default',[]),('sse2',['--sse2']),('avx2',['--avx2']),('scalar',['--no-dynamic-reduce-simd'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,'--bench-kernel',*opts],capture_output=True)
                assert q.returncode==0,q.stderr
                bins[label]=ex
            for count in (0,7,8,31,32,127,1024,4096):
                x=rng.getrandbits(64);data=struct.pack('<3Q',count,0,x);t=7
                for i,v in ((0,x),(31,(x+1)&MASK),(4095,(x-1)&MASK)):
                    if i<count:t=(t+v)&MASK if op=='+' else t^v
                expected=struct.pack('<Q',t);samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(op,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'operation':op,'count':count,'median_ns':med,'raw_ns':samples,'guard':med['default']<=med['scalar']*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'flags':next(x.split(':',1)[1].split() for x in info if x.startswith('flags')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'reduce_report.json').write_text(json.dumps(report,indent=2))
    print('V68_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

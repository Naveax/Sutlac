"""Paired invariant cell benchmark, independent arithmetic oracle."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v67 import build,oracle,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(67068);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for op in '+-^*':
            src.write_text(f'array a[16]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset a[k]=v\nwhile i<n\nset t=t{op}a[k]\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            bins={}
            for label,flags in [('default',[]),('disabled',['--no-invariant-cell'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                assert q.returncode==0,q.stderr
                bins[label]=ex
            for count in (0,1,17,127,20000,1048576):
                v=rng.getrandbits(64)|1;data=struct.pack('<3Q',count,7,v)
                expected=struct.pack('<Q',oracle(7,v,op,count))
                samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(op,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={k:statistics.median(v) for k,v in samples.items()}
                rows.append({'operation':op,'count':count,'median_ns':med,'raw_ns':samples,'guard':med['default']<=med['disabled']*1.05+50})
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'cell_report.json').write_text(json.dumps(report,indent=2))
    print('V67_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

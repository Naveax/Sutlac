"""V55 same-host hash ablation; ordinary oracle, randomized paired raw timings."""
import hashlib,json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v55 import build,scalar,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(55056)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for m,key in [(1099511628211,13),(1099511628211,0),(1099511628211,1<<63),(45,13),(45,0),(1,13),(6,13),(24,13),(0,13)]:
            src.write_text(f'array a[16]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset a[k]=v\nwhile i<n\nset t=(t^a[k])*{m}\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            bins={}
            for label,opts in [('default',[]),('disabled',['--no-hash-loop'])]:
                ex=p/label;ex.unlink(missing_ok=True);subprocess.run([c,src,'-o',ex,'--bench-kernel',*opts],check=True);bins[label]=ex
            for count in (17,127,128,20000,32749):
                data=struct.pack('<3Q',count,7,key);expected=struct.pack('<Q',scalar(7,key,m,count))
                samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and len(q.stdout)==16 and q.stdout[:8]==expected,(m,key,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                rows.append({'multiplier':str(m),'key':str(key),'count':count,'median_ns':{x:statistics.median(v) for x,v in samples.items()},'raw_ns':samples})
    report={'head':os.getenv('EXPECTED','local'),'source_sha256':hashlib.sha256((R/'firin_v55.c').read_bytes()).hexdigest(),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':101,'rows':rows}
    (R/'hash_report.json').write_text(json.dumps(report,indent=2))
    print('V55_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()

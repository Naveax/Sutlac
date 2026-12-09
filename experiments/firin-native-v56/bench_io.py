"""End-to-end process wall time: fresh launches, same harness, no subtraction."""
import hashlib,json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v56 import build
R=pathlib.Path(__file__).resolve().parent
def stats(v):
    s=sorted(v);m=statistics.median(s)
    return {'min':s[0],'median':m,'p95':s[(95*len(s)+99)//100-1],'p99':s[(99*len(s)+99)//100-1],'mad':statistics.median(abs(x-m) for x in s),'raw':v}
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(56057)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        cases=[('exit','exit 0\n',b'',b''),('echo','let a=input64\nwrite64 a\nexit 0\n',struct.pack('<Q',7),struct.pack('<Q',7))]
        for n in (2,5,9):
            names=list('abcdefghi')[:n];data=struct.pack('<'+'Q'*n,*range(n))
            cases.append((f'io{n}',''.join(f'let {x}=input64\n' for x in names)+''.join(f'write64 {x}\n' for x in names)+'exit 0\n',data,data))
        for n in (16,256,1024):
            data=struct.pack('<Q',n)+struct.pack('<Q',7)*n
            cases.append((f'loop{n}','let n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=input64\nwrite64 t\nset i=i+1\nend\nexit 0\n',data,data[8:]))
        for name,source,data,expected in cases:
            src.write_text(source);bins={}
            for label,opts in [('default',[]),('disabled',['--no-io-fast'])]:
                ex=p/label;ex.unlink(missing_ok=True);subprocess.run([c,src,'-o',ex,*opts],check=True);bins[label]=ex
            samples={x:[] for x in bins}
            for j in range(211):
                order=list(bins);rng.shuffle(order)
                for label in order:
                    start=time.perf_counter_ns()
                    q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                    elapsed=time.perf_counter_ns()-start
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
                    if j>=10:samples[label].append(elapsed)
            rows.append({'case':name,'bytes':{x:ex.stat().st_size for x,ex in bins.items()},'wall_ns':{x:stats(v) for x,v in samples.items()}})
    report={'head':os.getenv('EXPECTED','local'),'source_sha256':hashlib.sha256((R/'firin_v56.c').read_bytes()).hexdigest(),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':201,'rows':rows}
    (R/'io_report.json').write_text(json.dumps(report,indent=2))
    print('V56_BENCH '+json.dumps({**report,'rows':[{**x,'wall_ns':{k:{a:b for a,b in v.items() if a!='raw'} for k,v in x['wall_ns'].items()}} for x in rows]}))
if __name__=='__main__':main()

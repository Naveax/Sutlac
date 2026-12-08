"""V108 native polynomial vs unoptimized source baseline and matrix oracle, same-host."""
import json,os,pathlib,random,statistics,subprocess,tempfile,time
from test_v108 import build,source,powers,oracle,pack,MASK,FLAGS
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(108109);pows=powers();rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc';src.write_text(source(False));bins={};meta={}
        for label,flags in [('scalar',['--no-opt']),('gf2',['--gf2-v108','--gf2-v108-stats'])]:
            for domain in ('raw','wall'):
                ex=p/(label+domain);times=[]
                for _ in range(5):
                    ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                    q=subprocess.run([cc,src,'-o',ex,*flags,*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True)
                    times.append(time.perf_counter_ns()-start)
                bins[label,domain]=ex;meta[label+domain]={'bytes':ex.stat().st_size,'compile_ns':times,'stats':q.stderr.decode().strip()}
        for n in (0,1,8,32,127,256,257,1024,32749,1048576,1<<40,1<<63,MASK-32,MASK-1,MASK):
            x=rng.getrandbits(64);data=pack(n,0,x);expected=pack(oracle(pows,n,x))
            order0=[k for k in bins if n<=1048576 or k[0]=='gf2'];vals={a+b:[] for a,b in order0}
            for j in range(36):
                order=order0[:];rng.shuffle(order)
                for label,domain in order:
                    start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                    assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(n,label,domain,q)
                    if j>=5:vals[label+domain].append(int.from_bytes(q.stdout[8:16],'little') if domain=='raw' else elapsed)
            row={'n':n,'input':data.hex(),'p50':{k:statistics.median(v) for k,v in vals.items()},'meta':meta,'raw':vals}
            rows.append(row);print('V108_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()

"""V98 coefficient extraction same-host raw/wall/compile/size."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v98 import build,fixture,oracle,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(98099);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        for k in (7,11,13,15,17,19,23,27,31,33,63,127,255,257,(1<<32)-1,(1<<40)+1,(1<<63)-1,MASK-2):
            for repeat in (8,128):
                src.write_text(fixture(k,repeat));bins={};meta={}
                for label,flags in [('old',[]),('new',['--eq-v98','--eq-v98-stats']),('ssa_old',['--alloc-v91']),('ssa_new',['--alloc-v91','--eq-v98','--eq-v98-stats'])]:
                    for domain in ('raw','wall'):
                        ex=p/(label+domain);times=[]
                        for _ in range(5):
                            ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                            q=subprocess.run([cc,src,'-o',ex,*flags,*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True)
                            times.append(time.perf_counter_ns()-start)
                        meta[label+domain]={'bytes':ex.stat().st_size,'compile_ns':times,'stats':q.stderr.decode().strip()};bins[label,domain]=ex
                a,b=rng.getrandbits(64),rng.getrandbits(64);data=struct.pack('<2Q',a,b);expected=oracle(k,a,b,repeat)
                vals={a+b:[] for a,b in bins}
                for i in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);ns=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(k,repeat,label,q)
                        if i>=5:vals[label+domain].append(struct.unpack_from('<Q',q.stdout,8)[0] if domain=='raw' else ns)
                row={'coefficient':k,'repeat':repeat,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                rows.append(row);print('V98_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()

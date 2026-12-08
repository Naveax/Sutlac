"""V96 CFG same-host raw/wall/compile/size comparison."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v96 import build,fixture
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(96097);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        for kind in ('same_join','different_join','dead_trap','backedge','loop_invariant','zero_trip'):
            for repeat in (1,8,32):
                src.write_text(fixture(kind,repeat,True));bins={};meta={}
                for label,flags in [('old',[]),('new',['--cfg-v96','--cfg-v96-stats']),('ssa',['--cfg-v96','--alloc-v91','--cfg-v96-stats'])]:
                    for domain in ('raw','wall'):
                        ex=p/(label+domain);times=[]
                        for _ in range(5):
                            ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                            q=subprocess.run([cc,src,'-o',ex,*flags,*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True)
                            times.append(time.perf_counter_ns()-start)
                        meta[label+domain]={'bytes':ex.stat().st_size,'compile_ns':times,'stats':q.stderr.decode().strip()};bins[label,domain]=ex
                for a,n in ((3,0),(11,127),(rng.getrandbits(64),1024)):
                    data=struct.pack('<2Q',a,n);expected=subprocess.run([bins['old','wall']],input=data,capture_output=True,check=True).stdout
                    vals={a+b:[] for a,b in bins}
                    for i in range(36):
                        order=list(bins);rng.shuffle(order)
                        for label,domain in order:
                            start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);ns=time.perf_counter_ns()-start
                            assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(kind,repeat,label,q)
                            if i>=5:vals[label+domain].append(struct.unpack_from('<Q',q.stdout,8)[0] if domain=='raw' else ns)
                    row={'case':kind,'repeat':repeat,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                    rows.append(row);print('V96_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()

"""Same-host scheduler comparison. Static score is not a CPU counter."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v92 import build,fixture,words_for,stress
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(92093);rows=[]
    cases=[(n,fixture(n),lambda rng,n=n:words_for(n,rng.getrandbits(64),rng)) for n in ('ssa_dag_8','ssa_dag_32','ssa_dag_128','ssa_seq_8','ssa_seq_32','ssa_seq_128','ssa_mem_8','ssa_mem_32','ssa_mem_128','identity_mutation')]
    cases.extend(('pressure_'+str(n),stress(random.Random(92100+n),n),lambda rng:[rng.getrandbits(64) for _ in range(8)]) for n in (8,32,64))
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        for name,source,inputs in cases:
            src.write_text(source);opts=['--ssa-memory'] if 'mem' in name else []
            bins={};meta={}
            for label,flags in [('v91',['--alloc-v91']),('old_sched',['--alloc-v91','--ssa-schedule']),('v92',['--sched-v92','--sched-v92-stats'])]:
                for domain in ('raw','process'):
                    ex=p/(label+domain);ex.unlink(missing_ok=True)
                    q=subprocess.run([cc,src,'-o',ex,*opts,*flags,*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True)
                    meta[label+domain]={'size':ex.stat().st_size,'stats':q.stderr.decode().strip()}
                    bins[label,domain]=ex
            for j in range(3):
                v=inputs(rng);data=struct.pack('<'+'Q'*len(v),*v)
                ref=subprocess.run([bins['v91','process']],input=data,capture_output=True,check=True).stdout
                vals={a+b:[] for a,b in bins}
                for i in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);ns=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,ref,b'',16 if domain=='raw' else 8),(name,q)
                        if i>=5:vals[label+domain].append(struct.unpack_from('<Q',q.stdout,8)[0] if domain=='raw' else ns)
                row={'case':name,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                rows.append(row);print('V92_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()

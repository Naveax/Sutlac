"""V99 portfolio same-host V98 --auto-v89 comparison; not five-rival acceptance."""
import json,os,pathlib,random,statistics,subprocess,tempfile,time
from test_v99 import build,case_source,case_words,pack,CUSTOM
R=pathlib.Path(__file__).resolve().parent
CASES=('ssa_dag_8','ssa_dag_32','ssa_dag_128','ssa_seq_8','ssa_seq_32','ssa_seq_128','ssa_mem_32','ssa_mem_128','identity_factor','identity_mutation','fib_compact','coupled_compact','simd_add_4096','simd_xor_4096','affine_sum','lea17',*CUSTOM)
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(99100);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        for name in CASES:
            src.write_text(case_source(name));bins={};meta={}
            for label,compiler,flags in [('old',old,['--auto-v89']),('new',cc,['--auto-v99','--auto-v99-stats'])]:
                for domain in ('raw','wall'):
                    ex=p/(label+domain);times=[]
                    for _ in range(5):
                        ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                        q=subprocess.run([compiler,src,'-o',ex,*flags,*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True,timeout=60)
                        times.append(time.perf_counter_ns()-start)
                    meta[label+domain]={'bytes':ex.stat().st_size,'compile_ns':times,'stats':q.stderr.decode().strip()};bins[label,domain]=ex
            for v in case_words(name,rng,True):
                data=pack(v);expected=subprocess.run([bins['old','wall']],input=data,capture_output=True,timeout=10)
                if expected.returncode:continue
                assert len(expected.stdout)==8 and not expected.stderr,(name,expected)
                vals={a+b:[] for a,b in bins}
                for i in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=10);ns=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected.stdout,b'',16 if domain=='raw' else 8),(name,v,label,q,expected)
                        if i>=5:vals[label+domain].append(int.from_bytes(q.stdout[8:16],'little') if domain=='raw' else ns)
                row={'case':name,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                rows.append(row);print('V99_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()

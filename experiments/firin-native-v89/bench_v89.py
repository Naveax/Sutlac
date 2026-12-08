"""Same-host candidate comparison, not independent five-rival acceptance."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v89 import build,test_v85
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(89090);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        for kind in ('fib','triangle','coupled'):
            src.write_text(test_v85.fixture(kind,False))
            bins={};sizes={};compile_ns={}
            for label,opts in [('legacy',[]),('v85',['--matrix-jump']),('v88',['--matrix-budget']),('v89',['--auto-v89'])]:
                for domain in ('raw','process'):
                    ex=p/(label+domain);ex.unlink(missing_ok=True)
                    start=time.perf_counter_ns()
                    subprocess.run([cc,src,'-o',ex,*opts,*(['--bench-kernel'] if domain=='raw' else [])],check=True)
                    compile_ns[label+domain]=time.perf_counter_ns()-start
                    bins[label,domain]=ex;sizes[label+domain]=ex.stat().st_size
            for trips in (0,1,7,8,9,32,127,1024,1048576):
                v=[trips,0,*[rng.getrandbits(64) for _ in range(3)]]
                data=struct.pack('<5Q',*v);expected=struct.pack('<Q',test_v85.oracle(kind,*v)[0])
                samples={label+domain:[] for label,domain in bins}
                for j in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns()
                        q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=10)
                        wall=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(kind,trips,label,q)
                        val=struct.unpack_from('<Q',q.stdout,8)[0] if domain=='raw' else wall
                        if j>=5:samples[label+domain].append(val)
                stats={k:{'p50':statistics.median(a),'p95':sorted(a)[(len(a)*95+99)//100-1],'mad':statistics.median(abs(x-statistics.median(a)) for x in a),'raw':a} for k,a in samples.items()}
                row={'kind':kind,'trips':trips,'sizes':sizes,'compile_ns_single':compile_ns,'samples':stats}
                rows.append(row)
                print('V89_BENCH',json.dumps({'kind':kind,'trips':trips,'p50':{k:v['p50'] for k,v in stats.items()},'sizes':sizes}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows,'samples_per_cell':31,'units':'ns; raw kernel includes timer overhead'},indent=2))
if __name__=='__main__':main()

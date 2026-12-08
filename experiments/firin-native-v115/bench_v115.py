"""Same-host repeated dense loop benchmark. First CPUID stays timed.
Raw, pipe and executable size; separate masked feature test."""
import json,os,pathlib,random,statistics,subprocess,sys,tempfile,time
from test_v115 import build,pack,powers,expected,source,MASK,FLAGS
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from final_bench import stats,compile_one
from support import run,host,digest
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(115116);pows=powers();rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc';env=dict(os.environ)
        for copies in (1,2,4,8):
            src.write_text(source(copies,multi=False));bins={};commands={};meta={}
            modes=[('v112',old,['--gf2-pclmul-v112']),('cached',cc,['--gf2-cache-v115','--gf2-cache-v115-stats']),('mask112',old,['--gf2-pclmul-v112-mask']),('cachedmask',cc,['--gf2-cache-v115-mask']),('window4',old,['--gf2-adaptive-v113'])]
            for label,compiler,flags in modes:
                for domain in ('raw','wall'):
                    ex=p/(label+domain);bins[label,domain]=ex
                    commands[label,domain]=[compiler,src,'-o',ex,*flags,*(['--bench-kernel'] if domain=='raw' else [])]
            ct={k:[] for k in bins}
            for _ in range(5):
                order=list(bins);rng.shuffle(order)
                for k in order:ct[k].append(compile_one(commands[k],bins[k],env))
            for k in bins:meta[''.join(k)]={'bytes':bins[k].stat().st_size,'sha256':digest(bins[k]),'compile_ns':stats(ct[k])}
            for n in (0,1,257,32749,1<<63,0x5555555555555555,0xf0f0f0f0f0f0f0f0,MASK-1,MASK):
                v=(n,0,rng.getrandbits(64));data=pack(v);want=pack((expected(pows,copies,*v)[0],))
                vals={''.join(k):[] for k in bins}
                for j in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,want,b'',16 if domain=='raw' else 8),(copies,n,label,domain,q)
                        if j>=5:vals[label+domain].append(int.from_bytes(q.stdout[8:16],'little') if domain=='raw' else elapsed)
                row={'copies':copies,'n':str(n),'input':data.hex(),'p50':{k:statistics.median(v) for k,v in vals.items()},'meta':meta,'raw':vals}
                rows.append(row);print('V115_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','meta')}),flush=True)
            print('V115_META',json.dumps({'copies':copies,'meta':meta}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'host':host(),'rows':rows},indent=2))
if __name__=='__main__':main()

"""Local exploratory benchmark; run from any directory on Linux x86-64."""
import hashlib,json,os,pathlib,platform,random,statistics,struct,subprocess,tempfile,time
from test_v1 import build
ROOT=pathlib.Path(__file__).resolve().parent
N=20_000_000; REPS=11; COMPILES=7

def timed(args,**kwargs):
    t=time.perf_counter_ns(); r=subprocess.run(args,check=True,capture_output=True,timeout=30,**kwargs); return (time.perf_counter_ns()-t)/1e6,r.stdout

def stats(a):
    return {'median_ms':statistics.median(a),'min_ms':min(a),'max_ms':max(a),'raw_ms':a}

def main():
    rng=random.Random(20261203); affinity=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{affinity[0]})
    cc=os.environ.get('CC','cc');host={'platform':platform.platform(),'cpu':next((x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'unknown'),'cpu_affinity':affinity[0],'cc':subprocess.check_output([cc,'--version'],text=True).splitlines()[0],'n':N,'reps':REPS,'compile_reps':COMPILES,'source_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['firin_v1.c','test_v1.py','bench_v1.py','reference.c','smoke.stc','branch.stc']},'reference_flags':['-O3','-std=c17']}
    report={'host':host,'cases':{}}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);firin=p/'firin';build(firin)
        for name in ['smoke','branch']:
            bins={k:p/(name+'-'+k) for k in ['firin','firin_no_opt','c_o3']}; compile_times={k:[] for k in bins}; run_times={k:[] for k in bins}
            cmds={'firin':[firin,ROOT/(name+'.stc'),'-o',bins['firin']],'firin_no_opt':[firin,ROOT/(name+'.stc'),'-o',bins['firin_no_opt'],'--no-opt'],'c_o3':[cc,'-O3','-std=c17',*(['-DBRANCH'] if name=='branch' else []),ROOT/'reference.c','-o',bins['c_o3']]}
            for _ in range(COMPILES):
                order=list(bins);rng.shuffle(order)
                for k in order:
                    bins[k].unlink(missing_ok=True);t,_=timed(cmds[k]);compile_times[k].append(t)
            for n in [0,1,100,10000,N]:
                outputs=[timed([v],input=struct.pack('<Q',n))[1] for v in bins.values()];assert len(set(outputs))==1 and len(outputs[0])==8,(name,n,outputs)
            expected=outputs[0]
            for v in bins.values():
                for _ in range(2):assert timed([v],input=struct.pack('<Q',N))[1]==expected
            for _ in range(REPS):
                order=list(bins);rng.shuffle(order)
                for k in order:
                    t,o=timed([bins[k]],input=struct.pack('<Q',N));assert o==expected;run_times[k].append(t)
            report['cases'][name]={'checksum_le_hex':expected.hex(),'results':{k:{'compile':stats(compile_times[k]),'runtime':stats(run_times[k]),'bytes':bins[k].stat().st_size} for k in bins}}
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()

"""Exact-output native research benchmark; startup/I/O included, no cross-host ranking."""
import hashlib,json,os,pathlib,platform,random,statistics,struct,subprocess,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parent
V1=ROOT.parent/'firin-native-v1'
N=int(os.environ.get('FIRIN_N','20000000')); REPS=int(os.environ.get('FIRIN_REPS','11')); BUILDS=int(os.environ.get("FIRIN_BUILDS","7"))
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def timed(args,data=None):
    t=time.perf_counter_ns();r=subprocess.run([str(x) for x in args],input=data,check=True,capture_output=True,timeout=120);return (time.perf_counter_ns()-t)/1e6,r.stdout

def stats(xs):
    m=statistics.median(xs);return {'median_ms':m,'min_ms':min(xs),'max_ms':max(xs),'relative_mad':statistics.median(abs(x-m) for x in xs)/m,'raw_ms':xs}

def main():
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(20261204)
    files=[V1/'firin_v1.c',ROOT/'firin_v2.c',ROOT/'reference.c',ROOT/'smoke.stc',ROOT/'branch.stc',ROOT/'modulo.stc',ROOT/'bench_v2.py']
    report={'head':os.getenv('BENCH_SHA','local-uncommitted-source-hashes'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'platform':platform.platform(),'affinity':cpu,'iterations':N,'reps':REPS,'compile_reps':BUILDS,'method':'fresh process, pinned CPU, randomized interleaving, warmups, full 64-bit checksums; prebuilt compiler','sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'versions':{c:subprocess.check_output([c,'--version'],text=True).splitlines()[0] for c in ('gcc','clang','g++','clang++')},'cases':{}}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        for v,src in [(1,V1/'firin_v1.c'),(2,ROOT/'firin_v2.c')]:timed(['gcc',*FLAGS,src,'-o',p/f'firin{v}'])
        for case in ('smoke','branch','modulo'):
            cmds={};bins={}
            def native(k,cmd):
                out=p/(case+'-'+str(len(bins)));bins[k]=out;cmds[k]=cmd+['-o',out]
            for v in (1,2):
                if v==1 and case=='modulo':continue
                for opt in ('optimized','unoptimized'):
                    k=f'Firin v{v} {opt}';native(k,[p/f'firin{v}',ROOT/(case+'.stc')]);
                    if opt=='unoptimized':cmds[k].append('--no-opt')
            for cc,lang,label in [('gcc','c','C GCC'),('clang','c','C Clang'),('g++','c++','C++ GCC'),('clang++','c++','C++ Clang')]:
                native(label,[cc,'-O3','-x',lang,'-std='+('c17' if lang=='c' else 'c++20'),*(['-D'+case.upper()] if case!='smoke' else []),ROOT/'reference.c'])
            times={k:[] for k in bins};compile_times={k:[] for k in bins}
            for _ in range(BUILDS):
                order=list(bins);rng.shuffle(order)
                for k in order:bins[k].unlink(missing_ok=True);t,_=timed(cmds[k]);compile_times[k].append(t)
            for n in (0,1,2,7,100,10000,N):
                data=struct.pack('<Q',n);expected=timed([bins['C GCC']],data)[1];assert len(expected)==8
                for k,v in bins.items():assert timed([v],data)[1]==expected,(case,n,k)
            data=struct.pack('<Q',N)
            for k,v in bins.items():
                for _ in range(2):assert timed([v],data)[1]==expected
            for _ in range(REPS):
                order=list(bins);rng.shuffle(order)
                for k in order:t,out=timed([bins[k]],data);assert out==expected,(case,k);times[k].append(t)
            report['cases'][case]={'checksum_le_hex':expected.hex(),'results':{k:{'runtime':stats(times[k]),'compile':stats(compile_times[k]),'bytes':bins[k].stat().st_size} for k in bins}}
            print(case,[(k,round(statistics.median(v),3)) for k,v in times.items()],flush=True)
            (ROOT/'benchmark_native.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()

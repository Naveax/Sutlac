"""Same 64-bit binary I/O, actual calls vs inline. Exploratory wall-clock timing."""
import hashlib,json,os,pathlib,platform,random,statistics,struct,subprocess,tempfile,time
R=pathlib.Path(__file__).resolve().parent
V2=R.parent/'firin-native-v2'
N=int(os.environ.get('FIRIN_N','20000000')); REPS=int(os.environ.get('FIRIN_REPS','11'))
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def run(cmd,data=None):
    start=time.perf_counter_ns();p=subprocess.run([str(x) for x in cmd],input=data,capture_output=True,check=True,timeout=120);return (time.perf_counter_ns()-start)/1e6,p.stdout

def stats(xs):
    m=statistics.median(xs);return {'median_ms':m,'min_ms':min(xs),'max_ms':max(xs),'relative_mad':statistics.median(abs(x-m) for x in xs)/m,'raw_ms':xs}

def main():
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(20261206)
    report={'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'platform':platform.platform(),'affinity':cpu,'iterations':N,'samples':REPS,'method':'fresh process, exact binary I/O, two warmups, shuffled per repetition, pinned CPU','versions':{cc:subprocess.check_output([cc,'--version'],text=True).splitlines()[0] for cc in ['gcc','clang']},'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [R/'firin_v3.c',R/'reference.c',R/'function.stc',V2/'firin_v2.c',V2/'smoke.stc']}}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);run(['gcc',*FLAGS,R/'firin_v3.c','-o',p/'firin3']);run(['gcc',*FLAGS,V2/'firin_v2.c','-o',p/'firin2'])
        builds={'Firin v3 inline':[p/'firin3',R/'function.stc','-o',p/'v3-inline'],'Firin v3 call':[p/'firin3',R/'function.stc','-o',p/'v3-call','--no-inline'],'Firin v3 no-opt':[p/'firin3',R/'function.stc','-o',p/'v3-noopt','--no-opt'],'Firin v2 expression':[p/'firin2',V2/'smoke.stc','-o',p/'v2']}
        bins={k:v[3] for k,v in builds.items()}
        for cc in ('gcc','clang'):
            for mode in ('inline','call'):
                k=f'C {cc} {mode}';bins[k]=p/(cc+'-'+mode);builds[k]=[cc,'-O3','-std=c17',*(['-DNOINLINE'] if mode=='call' else []),R/'reference.c','-o',bins[k]]
        compile_ms={k:[] for k in bins}
        for _ in range(5):
            order=list(bins);rng.shuffle(order)
            for k in order:bins[k].unlink(missing_ok=True);t,_=run(builds[k]);compile_ms[k].append(t)
        for n in (0,1,2,7,100,10000,N):
            data=struct.pack('<Q',n);expected=run([bins['C gcc inline']],data)[1];assert len(expected)==8
            for k,v in bins.items():assert run([v],data)[1]==expected,(k,n)
        data=struct.pack('<Q',N)
        for v in bins.values():
            for _ in range(2):assert run([v],data)[1]==expected
        times={k:[] for k in bins}
        for _ in range(REPS):
            order=list(bins);rng.shuffle(order)
            for k in order:t,o=run([bins[k]],data);assert o==expected,(k,o);times[k].append(t)
        report['checksum_le_hex']=expected.hex();report['results']={k:{'runtime':stats(times[k]),'compile':stats(compile_ms[k]),'bytes':bins[k].stat().st_size,'build_command':[str(x) for x in builds[k]]} for k in bins}
        for k,row in report['results'].items():print(k,round(row['runtime']['median_ms'],3),round(row['compile']['median_ms'],3),row['bytes'])
        (R/'benchmark_functions.json').write_text(json.dumps(report,indent=2)+'\n')
        for k in ('Firin v3 inline','Firin v3 call'):
            raw=p/'raw';raw.write_bytes(bins[k].read_bytes()[176:]);(R/('disassembly-'+k.split()[-1]+'.txt')).write_bytes(subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',str(raw)]))
if __name__=='__main__':main()

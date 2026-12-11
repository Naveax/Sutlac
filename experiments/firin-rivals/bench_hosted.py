import hashlib,json,os,pathlib,platform,random,statistics,struct,subprocess,tempfile,time
R=pathlib.Path(__file__).resolve().parent
V=R.parent/'firin-native-v1'
N=20_000_000
REPS=5
def run(a,data=None):
    t=time.perf_counter_ns()
    p=subprocess.run([str(v) for v in a],input=data,capture_output=True,check=True,timeout=120)
    return (time.perf_counter_ns()-t)/1e6,p.stdout
def stats(v):return {'median_ms':statistics.median(v),'min_ms':min(v),'max_ms':max(v),'raw_ms':v}
def version(cmd):
    p=subprocess.run(cmd,check=True,capture_output=True,text=True);return (p.stdout+p.stderr).strip()
def main():
    rng=random.Random(20261203);cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
    report={'head':os.environ.get('BENCH_SHA','unknown'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'platform':platform.platform(),'affinity':cpu,'iterations':N,'reps':REPS,'method':'fresh process, startup and I/O included; same input, full output checked; randomized interleaving','versions':{k:version(a) for k,a in {'gcc':['gcc','--version'],'rust':['rustc','--version'],'zig':['zig','version'],'dotnet':['dotnet','--version']}.items()},'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [R/'reference.rs',R/'reference.zig',R/'csharp'/'Program.cs',V/'firin_v1.c',V/'smoke.stc',V/'branch.stc',V/'reference.c']},'cases':{}}
    with tempfile.TemporaryDirectory() as tmp:
        b=pathlib.Path(tmp)
        run(['gcc','-std=c17','-D_POSIX_C_SOURCE=200809L','-O2',V/'firin_v1.c','-o',b/'firin'])
        run(['dotnet','build',R/'csharp'/'Reference.csproj','-c','Release','-o',b/'cs','--nologo'])
        for case in ('smoke','branch'):
            f=b/(case+'-firin');c=b/(case+'-c');r=b/(case+'-rust');z=b/(case+'-zig')
            run([b/'firin',V/(case+'.stc'),'-o',f])
            run(['gcc','-O3','-std=c17',*(['-DBRANCH'] if case=='branch' else []),V/'reference.c','-o',c])
            run(['rustc','-C','opt-level=3',*(['--cfg','branch'] if case=='branch' else []),R/'reference.rs','-o',r])
            opt=b/'options.zig';opt.write_text('pub const branch = '+str(case=='branch').lower()+';\n')
            run(['zig','build-exe','-O','ReleaseFast','-lc','--dep','build_options','-Mroot='+str(R/'reference.zig'),'-Mbuild_options='+str(opt),'-femit-bin='+str(z)])
            cmds={'SUTLAC':[f],'C GCC':[c],'Rust':[r],'Zig':[z],'C#':['dotnet',b/'cs'/'Reference.dll',case]}
            for n in [0,1,2,100,10000,N]:
                inp=struct.pack('<Q',n);expected=run(cmds['C GCC'],inp)[1]
                for k,a in cmds.items():assert len(expected)==8 and run(a,inp)[1]==expected,(case,n,k)
            inp=struct.pack('<Q',N);times={k:[] for k in cmds}
            for _ in range(REPS):
                order=list(cmds);rng.shuffle(order)
                for k in order:
                    t,o=run(cmds[k],inp);assert o==expected,(case,k);times[k].append(t)
            report['cases'][case]={'checksum_le_hex':expected.hex(),'results':{k:stats(t) for k,t in times.items()}}
            print('BENCHMARK_CASE '+json.dumps({case:report['cases'][case]}),flush=True)
    print('BENCHMARK_REPORT '+json.dumps(report),flush=True)
    pathlib.Path('firin-hosted-results.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()

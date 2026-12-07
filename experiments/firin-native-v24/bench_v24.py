"""Nested-function workload; matched binary I/O, randomized interleaved measurements."""
import hashlib,json,os,pathlib,platform,random,statistics,struct,subprocess,tempfile,time
OUT=pathlib.Path(__file__).resolve().parent
R=OUT.parent/'firin-native-v16'
CASE=os.getenv('FIRIN_CASE','nested')
assert CASE in ('nested','early','predicate','width','sum','array','array_state')
STC=R/(CASE+'.stc'); OLD=STC
ARRAY=CASE in ('array','array_state')
STATE=CASE=='array_state'
RUST=R/('array_reference.rs' if ARRAY else CASE+'_reference.rs')
REF=R/('array_reference.c' if ARRAY else 'sum_reference.c' if CASE=='sum' else 'width_reference.c' if CASE=='width' else 'predicate_reference.c' if CASE=='predicate' else 'early_reference.c' if CASE=='early' else 'reference.c')
N=int(os.getenv('FIRIN_N','2000' if ARRAY else '20000000')); REPS=int(os.getenv('FIRIN_REPS','7'))
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def run(cmd,data=None):
    t=time.perf_counter_ns()
    p=subprocess.run([str(x) for x in cmd],input=data,capture_output=True,timeout=120)
    elapsed=(time.perf_counter_ns()-t)/1e6
    if p.returncode:
        raise RuntimeError(f"command {cmd!r} exited {p.returncode}: {p.stderr.decode(errors='replace')}")
    return elapsed,p.stdout

def stats(xs):
    m=statistics.median(xs);return {'median_ms':m,'min_ms':min(xs),'max_ms':max(xs),'relative_mad':statistics.median(abs(x-m) for x in xs)/m,'raw_ms':xs}

def main():
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(20261206)
    report={'head':os.getenv('EXPECTED','local'),'case':CASE,'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'platform':platform.platform(),'affinity':cpu,'iterations':N,'samples':REPS,'method':'fresh process; exact binary I/O; two warmups; shuffled interleaving; pinned CPU','versions':{cc:subprocess.check_output([cc,'--version'],text=True).splitlines()[0] for cc in ['gcc','clang']},'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [OUT/'firin_v24.c',R.parent/'firin-native-v23'/'firin_v23.c',R.parent/'firin-native-v22'/'firin_v22.c',R.parent/'firin-native-v21'/'firin_v21.c',R.parent/'firin-native-v20'/'firin_v20.c',R.parent/'firin-native-v19'/'firin_v19.c',R.parent/'firin-native-v18'/'firin_v18.c',R.parent/'firin-native-v17'/'firin_v17.c',R/'firin_v16.c',STC,OLD,REF,OUT/'bench_v24.py',R.parent/'firin-native-v15'/'firin_v15.c']}}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);run(['gcc',*FLAGS,OUT/'firin_v24.c','-o',p/'firin'])
        run(['gcc',*FLAGS,R/'firin_v16.c','-o',p/'firin16'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v17'/'firin_v17.c','-o',p/'firin17'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v18'/'firin_v18.c','-o',p/'firin18'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v19'/'firin_v19.c','-o',p/'firin19'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v20'/'firin_v20.c','-o',p/'firin20'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v21'/'firin_v21.c','-o',p/'firin21'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v22'/'firin_v22.c','-o',p/'firin22'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v23'/'firin_v23.c','-o',p/'firin23'])
        run(['gcc',*FLAGS,R.parent/'firin-native-v15'/'firin_v15.c','-o',p/'firin15'])
        bins={'Firin v15':p/'v15','Firin v16':p/'v16','Firin v17':p/'v17','Firin v18':p/'v18','Firin v19':p/'v19','Firin v20':p/'v20','Firin v21':p/'v21','Firin v22':p/'v22','Firin v23':p/'v23'};builds={'Firin v15':[p/'firin15',OLD,'-o',p/'v15'],'Firin v16':[p/'firin16',OLD,'-o',p/'v16'],'Firin v17':[p/'firin17',OLD,'-o',p/'v17'],'Firin v18':[p/'firin18',OLD,'-o',p/'v18'],'Firin v19':[p/'firin19',OLD,'-o',p/'v19'],'Firin v20':[p/'firin20',OLD,'-o',p/'v20'],'Firin v21':[p/'firin21',OLD,'-o',p/'v21'],'Firin v22':[p/'firin22',OLD,'-o',p/'v22'],'Firin v23':[p/'firin23',OLD,'-o',p/'v23']}
        for mode,flags in [('default',[]),('no-reg-direct',['--no-reg-direct']),('no-mem-opt',['--no-mem-opt']),('no-reg-mem',['--no-reg-direct','--no-mem-opt']),('no-const-call',['--no-const-call']),('no-const-fold',['--no-const-fold']),('no-dce',['--no-dce']),('no-inline',['--no-inline']),('no-opt',['--no-opt']),*([('no-virtual-array',['--no-virtual-array']),('no-init-fold',['--no-init-fold']),('no-reduce',['--no-reduce']),('no-compose',['--no-compose']),('no-vector',['--no-compose','--no-vector']),('sse2',['--no-compose','--sse2']),('avx2',['--no-compose','--avx2'])] if ARRAY else [])]:
            k='Firin '+mode;bins[k]=p/mode;builds[k]=[p/'firin',STC,'-o',bins[k],*flags]
        for cc in ('gcc','clang'):
            for mode in (('inline','closed') if CASE in ('width','sum') else ('inline','native','closed','closed-native') if ARRAY else ('inline','call')):
                k=cc+' '+mode;bins[k]=p/(cc+'-'+mode);builds[k]=[cc,'-O3','-std=c17',*(['-DNOINLINE'] if mode=='call' else ['-DCLOSED','-march=native'] if mode=='closed-native' else ['-DCLOSED'] if mode=='closed' else ['-march=native'] if mode=='native' else []),*(['-DSTATE'] if STATE else []),REF,'-o',bins[k]]
        if CASE in ('predicate','width','sum','array','array_state'):
            k='Rust O3';bins[k]=p/'rust';builds[k]=['rustc','-C','opt-level=3',*(['--cfg','state'] if STATE else []),RUST,'-o',bins[k]]
            if ARRAY:
                k='Rust native';bins[k]=p/'rust-native';builds[k]=['rustc','-C','opt-level=3','-C','target-cpu=native',*(['--cfg','state'] if STATE else []),RUST,'-o',bins[k]]
                k='Rust closed-native';bins[k]=p/'rust-closed-native';builds[k]=['rustc','-C','opt-level=3','-C','target-cpu=native','--cfg','closed',*(['--cfg','state'] if STATE else []),RUST,'-o',bins[k]]
            if CASE in ('width','sum'):
                k='Rust closed';bins[k]=p/'rust-closed';builds[k]=['rustc','-C','opt-level=3','--cfg','closed',RUST,'-o',bins[k]]
            report['versions']['rustc']=subprocess.check_output(['rustc','--version'],text=True).strip()
            report['sha256'][RUST.name]=hashlib.sha256((RUST).read_bytes()).hexdigest()
        if CASE=='array':
            for cc in ('gcc','clang'):
                key=cc+' folded-native';bins[key]=p/(cc+'-folded');builds[key]=[cc,'-O3','-march=native','-std=c17',(R.parent/'firin-native-v18'/'folded_reference.c'),'-o',bins[key]]
            key='Rust folded-native';bins[key]=p/'rust-folded';builds[key]=['rustc','-C','opt-level=3','-C','target-cpu=native',(R.parent/'firin-native-v18'/'folded_reference.rs'),'-o',bins[key]]
            for f in ('folded_reference.c','folded_reference.rs'):report['sha256'][f]=hashlib.sha256((R.parent/'firin-native-v18'/f).read_bytes()).hexdigest()
        builds_ms={k:[] for k in bins}
        for _ in range(5):
            order=list(bins);rng.shuffle(order)
            for k in order:bins[k].unlink(missing_ok=True);t,_=run(builds[k]);builds_ms[k].append(t)
        if ARRAY:
            assert b'\x66\x0f\xd4' in bins['Firin no-compose'].read_bytes()
            assert b'\x66\x0f\xd4' not in bins['Firin no-vector'].read_bytes()
            report['cpu_flags']=next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('flags'))
            assert b'\xc5\xf8\x77' in bins['Firin no-compose'].read_bytes()
            assert b'\xc5\xf8\x77' not in bins['Firin sse2'].read_bytes()
            signature=b'\x62\xf3\xfd\x48\x3b\xd8\x01'
            assert signature in bins['Firin no-compose'].read_bytes()
            assert signature not in bins['Firin avx2'].read_bytes()
            for key in ('Firin default','Firin no-compose','Firin avx2','Firin sse2','Firin no-vector'):
                raw=p/'raw';raw.write_bytes(bins[key].read_bytes()[176:])
                disasm=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',str(raw)],text=True)
                (OUT/('disasm_'+CASE+'_'+key.replace(' ','_')+'_'+str(N)+'.txt')).write_text(disasm)
        for n in (0,1,2,7,100,1000 if ARRAY else 10000,N):
            data=struct.pack('<Q',n);expected=run([bins['gcc inline']],data)[1];assert len(expected)==8
            for k,v in bins.items():assert run([v],data)[1]==expected,(k,n)
        data=struct.pack('<Q',N)
        for v in bins.values():
            for _ in range(2):assert run([v],data)[1]==expected
        times={k:[] for k in bins}
        for _ in range(REPS):
            order=list(bins);rng.shuffle(order)
            for k in order:t,o=run([bins[k]],data);assert o==expected,(k,o);times[k].append(t)
        report['checksum_le_hex']=expected.hex();report['results']={k:{'runtime':stats(times[k]),'compile':stats(builds_ms[k]),'bytes':bins[k].stat().st_size,'build_command':[str(x) for x in builds[k]]} for k in bins}
        for k,row in report['results'].items():print(k,round(row['runtime']['median_ms'],3),round(row['compile']['median_ms'],3),row['bytes'])
        (OUT/('benchmark_'+CASE+'_'+str(N)+'.json')).write_text(json.dumps(report,indent=2)+'\n')
        print('BENCHMARK_REPORT '+json.dumps(report),flush=True)
if __name__=='__main__':main()

"""Actual emitted body timing: pinned host, randomized fresh-process
samples, in-process CLOCK_MONOTONIC_RAW, normal output verified."""
import hashlib,json,os,pathlib,random,statistics,struct,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def main():
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu})
    rng=random.Random(20020);rows={}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin'
        subprocess.run(['gcc',*FLAGS,R/'firin_v24.c','-o',c],check=True)
        priors={}
        for version in (22,23):
            prior=p/f'firin{version}';subprocess.run(['gcc',*FLAGS,R.parent/f'firin-native-v{version}'/f'firin_v{version}.c','-o',prior],check=True);priors[version]=prior
        for case in ('array','array_state','empty','constant','constant_call','register'):
            src=p/(case+'.stc')
            if case=='register':
                src.write_text('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case=='constant_call':
                src.write_text('fn f(a,b)\nreturn (a*7+b)%997\nend\nfn g(a,b)\nreturn f(a,b)*3+5\nend\nlet n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^g(123,456))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case=='constant':
                src.write_text('let n=input64\nlet a=13\nlet b=19\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^((a*b+17)*(a+b+11)))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            else:
                src.write_text('let n=input64\nwrite64 n\nexit 0\n' if case=='empty' else (R.parent/'firin-native-v16'/(case+'.stc')).read_text())
            # Empty calibration has prefix==timer_end; it measures the clock pair plus bookkeeping.
            modes={'default':[],'no-reg-direct':['--no-reg-direct'],'no-mem-opt':['--no-mem-opt'],'no-reg-mem':['--no-reg-direct','--no-mem-opt'],'no-const-call':['--no-const-call'],'no-const-fold':['--no-const-fold'],'no-dce':['--no-dce'],'no-virtual-array':['--no-virtual-array'],'no-init-fold':['--no-init-fold'],'no-compose':['--no-compose']}
            bins={};ref=p/'ref';ref.unlink(missing_ok=True)
            subprocess.run([c,src,'-o',ref,'--no-opt'],check=True)
            data=struct.pack('<QQQ',20000,7,9) if case=='register' else struct.pack('<Q',20000)
            expected=subprocess.check_output([ref],input=data,timeout=10)
            for name,flags in modes.items():
                exe=p/(case+'-'+name);subprocess.run([c,src,'-o',exe,'--bench-kernel',*flags],check=True);bins[name]=exe
            for version,prior in priors.items():
                previous=p/(case+f'-v{version}');subprocess.run([prior,src,'-o',previous,'--bench-kernel'],check=True);bins[f'v{version}']=previous
            values={k:[] for k in bins}
            for j in range(105):
                order=list(bins);rng.shuffle(order)
                for k in order:
                    out=subprocess.check_output([bins[k]],input=data,timeout=10)
                    assert len(out)==16 and out[:8]==expected,(case,k,out,expected)
                    elapsed=struct.unpack_from('<Q',out,8)[0]
                    if j>=4:values[k].append(elapsed)
            rows[case]={k:{'median_ns':statistics.median(v),'min_ns':min(v),'max_ns':max(v),'raw_ns':v} for k,v in values.items()}
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'affinity':cpu,'samples':101,'compiler_sha256':hashlib.sha256((R/'firin_v24.c').read_bytes()).hexdigest(),'method':'body only after declarations and before final output, excludes process launch, prologue, zero fill, CPUID and input/output; includes clock pair overhead, no subtraction','results':rows}
    (R/'kernel_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('KERNEL_REPORT '+json.dumps(report),flush=True)
if __name__=='__main__':main()

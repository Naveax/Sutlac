"""Opt-in TSC ABI smoke and paired timing on the same pinned CPU.
Reference ticks are not CPU cycles; no conversion or overhead subtraction."""
import hashlib,json,os,pathlib,random,statistics,struct,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def stats(v):
    m=statistics.median(v);return {'median':m,'min':min(v),'max':max(v),'mad':statistics.median(abs(x-m) for x in v),'raw':v}
def main():
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(27027)
    flags=next(x.split(':',1)[1].split() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('flags'))
    supported='rdtscp' in flags and 'constant_tsc' in flags and 'nonstop_tsc' in flags
    rows={}
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin'
        subprocess.run([os.environ.get('CC','gcc'),*FLAGS,R/'firin_v27.c','-o',c],check=True)
        for case in ('empty','array','array_state','register'):
            src=p/(case+'.stc')
            if case=='empty':src.write_text('let n=input64\nwrite64 n\nexit 0\n')
            elif case=='register':src.write_text('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            else:src.write_text((R.parent/'firin-native-v16'/(case+'.stc')).read_text())
            data=lambda n:struct.pack('<QQQ',n,7,9) if case=='register' else struct.pack('<Q',n)
            ref=p/(case+'-ref');subprocess.run([c,src,'-o',ref,'--no-opt'],check=True)
            bins={}
            for mode,opts in [('raw',['--bench-kernel']),('tsc',['--bench-tsc']),('tsc-no-opt',['--bench-tsc','--no-opt'])]:
                exe=p/(case+'-'+mode);subprocess.run([c,src,'-o',exe,*opts],check=True);bins[mode]=exe
            for n in (0,1,2,17):
                expected=subprocess.check_output([ref],input=data(n),timeout=10)
                for mode,exe in bins.items():
                    q=subprocess.run([exe],input=data(n),capture_output=True,timeout=10)
                    if mode.startswith('tsc') and q.returncode==77 and not supported:continue
                    assert q.returncode==0 and len(q.stdout)==16 and q.stdout[:8]==expected,(case,mode,n,q)
            probe=subprocess.run([bins['tsc']],input=data(2),capture_output=True,timeout=10)
            if probe.returncode==77:
                assert not supported,(case,flags,probe)
                rows[case]={'status':'unsupported','exit':77};continue
            assert probe.returncode==0
            payload=data(20000);expected=subprocess.check_output([ref],input=payload,timeout=10)
            samples={'raw':[],'tsc':[]}
            for j in range(205):
                order=list(samples);rng.shuffle(order)
                for mode in order:
                    out=subprocess.check_output([bins[mode]],input=payload,timeout=10)
                    assert len(out)==16 and out[:8]==expected,(case,mode,out)
                    if j>=4:samples[mode].append(struct.unpack_from('<Q',out,8)[0])
            rows[case]={'status':'pass','checksum':expected.hex(),'raw_ns':stats(samples['raw']),'tsc_ticks':stats(samples['tsc'])}
    report={'head':os.getenv('EXPECTED','local'),'compiler_sha256':hashlib.sha256((R/'firin_v27.c').read_bytes()).hexdigest(),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'affinity':cpu,'cpu_flags':flags,'samples':201,'method':'paired fresh processes, pinned CPU, MFENCE/RDTSCP/LFENCE, TSC_AUX match, invariant TSC required, empty calibration separate, no subtraction or conversion','results':rows}
    (R/'tsc_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('TSC_REPORT '+json.dumps(report),flush=True)
if __name__=='__main__':main()

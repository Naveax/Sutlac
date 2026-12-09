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
        subprocess.run([os.environ.get('CC','gcc'),*FLAGS,R/'firin_v53.c','-o',c],check=True)
        for case in ('empty','array','array_state','register','constant','constant_call','invariant','repeated','scheduled','super45','super81','dep0','dep1','dep2','dep4','dep8','scheduled_zero','scheduled_one','scheduled_negative','scheduled_pow2','scheduled_negpow2','lea7','lea11','lea13','lea17','lea19','lea21','lea37','lea41','lea73','chain3','chain6','chain12','reuse2','reuse4','reuse8','dep6','dep10','dep12','dep16','dep24','dep256','dep65536','dep4294967296','dep9223372036854775808','dep18446744073709551614','odd1','odd3','odd7','odd45','odd81','oddhigh45'):
            src=p/(case+'.stc')
            if case=='empty':src.write_text('let n=input64\nwrite64 n\nexit 0\n')
            elif case=='register':src.write_text('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case in ('super45','super81'):src.write_text('let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[5:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case.startswith('reuse'):
                expr='t'
                for j in range(int(case[5:])):expr=f'({expr}{"+^*-"[j%4]}a[k])'
                src.write_text('array a[4096]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=0\nlet t=7\nset a[k]=v\nwhile i<n\nset t='+expr+'\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case.startswith('chain'):
                expr='t'
                terms=[('+','a'),('^','b'),('*','c'),('-','d'),('+','e'),('^','f')]
                for j in range(int(case[5:])):
                    op,rhs=terms[j%len(terms)];expr=f'({expr}{op}{rhs})'
                src.write_text('let n=input64\nlet i=0\nlet t=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdef')+f'while i<n\nset t={expr}\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case.startswith('lea'):src.write_text('let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[3:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case.startswith('odd'):
                m=case[7:] if case.startswith('oddhigh') else case[3:]
                src.write_text('let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+m+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case.startswith('dep'):src.write_text('let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*'+case[3:]+'+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case.startswith('scheduled'):src.write_text('let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=0\nlet t=0\nlet s=0\nwhile i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\nwrite64 s\nexit 0\n')
            elif case=='repeated':src.write_text('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(a*b)+((a*b)^t)\nset a=a+1\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case=='invariant':src.write_text('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^(a*b))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case=='constant':src.write_text('let n=input64\nlet a=13\nlet b=19\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^((a*b+17)*(a+b+11)))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            elif case=='constant_call':src.write_text('fn f(a,b)\nreturn (a*7+b)%997\nend\nfn g(a,b)\nreturn f(a,b)*3+5\nend\nlet n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^g(123,456))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            else:src.write_text((R.parent/'firin-native-v16'/(case+'.stc')).read_text())
            data=lambda n:struct.pack('<QQ',n,(1<<63) if case.startswith('oddhigh') else 0) if case.startswith('odd') else struct.pack('<3Q',n,17,13) if case.startswith('reuse') else struct.pack('<8Q',n,7,11,13,17,19,23,29) if case.startswith('chain') else struct.pack('<QQ',n,13) if case in ('super45','super81') or case.startswith('dep') or case.startswith('lea') else struct.pack('<QQQQQ',n,7,9,11,({'scheduled_zero':0,'scheduled_one':1,'scheduled_negative':-1,'scheduled_pow2':256,'scheduled_negpow2':-256}.get(case,22)-9)&((1<<64)-1)) if case.startswith('scheduled') else struct.pack('<QQQ',n,7,9) if case in ('register','invariant','repeated') else struct.pack('<Q',n)
            ref=p/(case+'-ref');subprocess.run([c,src,'-o',ref,'--no-opt'],check=True)
            bins={}
            for mode,opts in [('raw',['--bench-kernel']),('tsc',['--bench-tsc']),('tsc-no-opt',['--bench-tsc','--no-opt']),('raw-no-odd-affine',['--bench-kernel','--no-odd-affine']),('tsc-no-odd-affine',['--bench-tsc','--no-odd-affine']),('raw-no-pair-avx2',['--bench-kernel','--no-pair-avx2']),('tsc-no-pair-avx2',['--bench-tsc','--no-pair-avx2']),('raw-no-pair-simd',['--bench-kernel','--no-pair-simd']),('tsc-no-pair-simd',['--bench-tsc','--no-pair-simd'])]:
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
            samples={'raw':[],'tsc':[],'raw-no-odd-affine':[],'tsc-no-odd-affine':[],'raw-no-pair-avx2':[],'tsc-no-pair-avx2':[],'raw-no-pair-simd':[],'tsc-no-pair-simd':[]}
            for j in range(205):
                order=list(samples);rng.shuffle(order)
                for mode in order:
                    out=subprocess.check_output([bins[mode]],input=payload,timeout=10)
                    assert len(out)==16 and out[:8]==expected,(case,mode,out)
                    if j>=4:samples[mode].append(struct.unpack_from('<Q',out,8)[0])
            rows[case]={'status':'pass','checksum':expected.hex(),'raw_ns':stats(samples['raw']),'tsc_ticks':stats(samples['tsc']),'raw_no_odd_affine_ns':stats(samples['raw-no-odd-affine']),'tsc_no_odd_affine_ticks':stats(samples['tsc-no-odd-affine']),'raw_no_pair_avx2_ns':stats(samples['raw-no-pair-avx2']),'tsc_no_pair_avx2_ticks':stats(samples['tsc-no-pair-avx2']),'raw_no_pair_simd_ns':stats(samples['raw-no-pair-simd']),'tsc_no_pair_simd_ticks':stats(samples['tsc-no-pair-simd'])}
    report={'head':os.getenv('EXPECTED','local'),'compiler_sha256':hashlib.sha256((R/'firin_v53.c').read_bytes()).hexdigest(),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'affinity':cpu,'cpu_flags':flags,'samples':201,'method':'paired fresh processes, pinned CPU, MFENCE/RDTSCP/LFENCE, TSC_AUX match, invariant TSC required, empty calibration separate, no subtraction or conversion','results':rows}
    (R/'tsc_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('TSC_REPORT '+json.dumps(report),flush=True)
if __name__=='__main__':main()

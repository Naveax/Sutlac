"""Same-host, same-input, checksum-verified C/C++/Rust/Fırın body comparison.
Clock overhead is reported separately, not subtracted. No language-wide claim."""
import hashlib,json,os,pathlib,platform,random,statistics,struct,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent
P=R.parent/'firin-native-v24'
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
SOURCES=[
    (R.parent/'firin-native-v16'/'array.stc').read_text(),
    (R.parent/'firin-native-v16'/'array_state.stc').read_text(),
    'let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\nwrite64 t\nexit 0\n',
    'fn f(a,b)\nreturn (a*7+b)%997\nend\nfn g(a,b)\nreturn f(a,b)*3+5\nend\nlet n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^g(123,456))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n',
    'let n=input64\nlet a=13\nlet b=19\nlet i=0\nlet t=0\nwhile i<n\nset t=(t^((a*b+17)*(a+b+11)))*3+i\nset i=i+1\nend\nwrite64 t\nexit 0\n',
    'let n=input64\nwrite64 n\nexit 0\n']
NAMES=['array','array_state','register','constant_call','constant','empty']
def data(case,n):return struct.pack('<QQQ',n,7,9) if case==2 else struct.pack('<Q',n)
def stats(xs):
    m=statistics.median(xs)
    return {'median_ns':m,'min_ns':min(xs),'max_ns':max(xs),'mad_ns':statistics.median(abs(x-m) for x in xs),'raw_ns':xs}
def main():
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});rng=random.Random(26026)
    rows={};flags=['-O3','-march=native'];versions={}
    for cc in ('gcc','clang','g++','clang++','rustc'):versions[cc]=subprocess.check_output([cc,'--version'],text=True).splitlines()[0]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);firin=p/'firin';subprocess.run(['gcc',*FLAGS,P/'firin_v24.c','-o',firin],check=True)
        for case,(name,source) in enumerate(zip(NAMES,SOURCES)):
            src=p/'case.stc';src.write_text(source);bins={};commands={}
            ref=p/'ref';ref.unlink(missing_ok=True);subprocess.run([firin,src,'-o',ref,'--no-opt'],check=True)
            for label,opts in [('Firin V24',[]),('Firin no-reg-mem',['--no-reg-direct','--no-mem-opt'])]:
                exe=p/(name+label.replace(' ','_'));bins[label]=exe;commands[label]=[firin,src,'-o',exe,'--bench-kernel',*opts]
            for cc in ('gcc','clang','g++','clang++'):
                exe=p/(name+cc);bins[cc]=exe
                commands[cc]=[cc,*flags,'-x','c++' if '++' in cc else 'c','-std=c++20' if '++' in cc else '-std=c17',f'-DCASE={case}',R/'reference.c','-o',exe]
            exe=p/(name+'rust');bins['rustc']=exe;commands['rustc']=['rustc','--edition=2021','-C','opt-level=3','-C','target-cpu=native',R/'reference.rs','-o',exe]
            for label,cmd in commands.items():
                if label in ('gcc','clang','g++','clang++'):
                    assert '-std='+('c++20' if '++' in label else 'c17') in cmd
                subprocess.run(cmd,check=True,env=dict(os.environ,CASE=str(case)),timeout=120)
            for n in (0,1,2,17,20000):
                payload=data(case,n);expected=subprocess.check_output([ref],input=payload,timeout=10)
                for label,exe in bins.items():
                    out=subprocess.check_output([exe],input=payload,timeout=10)
                    assert len(out)==16 and out[:8]==expected,(name,n,label,out,expected)
            elapsed={k:[] for k in bins}
            for j in range(105):
                order=list(bins);rng.shuffle(order)
                for label in order:
                    out=subprocess.check_output([bins[label]],input=data(case,20000),timeout=10)
                    assert len(out)==16 and out[:8]==expected,(name,label,out)
                    if j>=4:elapsed[label].append(struct.unpack_from('<Q',out,8)[0])
            rows[name]={'checksum':expected.hex(),'results':{label:dict(stats(v),bytes=bins[label].stat().st_size,command=[str(x) for x in commands[label]]) for label,v in elapsed.items()}}
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'platform':platform.platform(),'affinity':cpu,'samples':101,'iterations':20000,'versions':versions,'sha256':{str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in (P/'firin_v24.c',R/'reference.c',R/'reference.rs',R/'bench_rivals.py')},'method':'CLOCK_MONOTONIC_RAW syscall, body only, randomized interleaved fresh processes, no timer subtraction; rivals use hand-equivalent affine formulas and may avoid state materialization; C/C++ share source; call boundary/clock wrapper differ','results':rows}
    (R/'rivals_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('RIVALS_REPORT '+json.dumps(report),flush=True)
if __name__=='__main__':main()
